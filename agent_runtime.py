import json

import httpx

from context_builder import build_system_prompt
from debug_utils import debug_json, truncate, ts

DEBUG = 1

# Max times the agent can call tools before stopping
MAX_TOOL_ROUNDS = 5
MAX_OUTPUT_TOKENS = 4096


class AgentRuntime:
    def __init__(self, model, api_key, skills):
        self.model = model
        self.api_key = api_key
        self.skills = skills

    async def run(self, history, session_id, callbacks):
        # Callback to send the final response to the user (Defined in ./telegram_channel.py)
        on_token = callbacks.get("on_token")

        # Callback to notify the user when a tool is being used (Defined in ./telegram_channel.py)
        on_tool_use = callbacks.get("on_tool_use")

        # Build system prompt
        system_prompt = build_system_prompt(self.skills.get_active_skills())

        # Convert session history to Responses API input format
        messages = [
            {"role": m["role"], "content": m["content"]}
            for m in history
            if m.get("role") in {"user", "assistant"}
        ]

        # Tool definitions from all loaded skills
        tools = self.skills.get_tools()

        response = ""
        rounds = 0
        previous_response_id = None
        next_input = self._build_response_input(messages)

        # Tool loop: model may request tools, we execute them and feed results back
        while rounds < MAX_TOOL_ROUNDS:
            rounds += 1

            result = await self._call_openai(
                system_prompt=system_prompt,
                input_items=next_input,
                tools=tools if tools else None,
                previous_response_id=previous_response_id,
            )

            # If the model wants to use tools, execute them and loop back
            if result["tool_calls"]:
                previous_response_id = result["response_id"]
                next_input = []

                for tool_call in result["tool_calls"]:
                    if on_tool_use:
                        await on_tool_use(tool_call["name"], tool_call["input"])

                    tool_result = await self.skills.execute_tool(
                        tool_call["name"],
                        tool_call["input"],
                        {"session_id": session_id},
                    )

                    next_input.append(
                        {
                            "type": "function_call_output",
                            "call_id": tool_call["call_id"],
                            "output": json.dumps(tool_result, ensure_ascii=False),
                        }
                    )

                continue

            # If no tools needed, emit the final response
            if result["text"]:
                if on_token:
                    await on_token(result["text"])
                response = result["text"]

            break

        return response

    async def _call_openai(self, system_prompt, input_items, tools, previous_response_id=None):
        if not self.api_key:
            raise Exception("Missing OPENAI_API_KEY")
        if not self.model:
            raise Exception("Missing MODEL_NAME")

        body = {
            "model": self.model,
            "instructions": system_prompt,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "input": input_items,
        }

        if previous_response_id:
            body["previous_response_id"] = previous_response_id

        if tools:
            body["tools"] = [
                {
                    "type": "function",
                    "name": t["name"],
                    "description": t.get("description", ""),
                    "parameters": t.get("parameters", {"type": "object", "properties": {}}),
                }
                for t in tools
            ]
            body["tool_choice"] = "auto"

        if DEBUG:
            print(f"\n[{ts()}] === OpenAI request debug ===")
            print("request body:\n" + truncate(debug_json(body)))
            print(f"[{ts()}] === End OpenAI request debug ===\n", flush=True)

        try:
            async with httpx.AsyncClient(timeout=120) as client:
                res = await client.post(
                    "https://api.openai.com/v1/responses",
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {self.api_key}",
                    },
                    json=body,
                )
        except httpx.ConnectError as e:
            raise Exception(f"Could not connect to OpenAI API: {e}")
        except httpx.TimeoutException as e:
            raise Exception(f"OpenAI API timed out: {e}")

        data = None

        if DEBUG:
            print(f"\n[{ts()}] === OpenAI response debug ===")
            print(f"status_code: {res.status_code}")
            try:
                data = res.json()
                print("response json:\n" + truncate(debug_json(data)))
            except Exception:
                print("response text (non-json):\n" + truncate(res.text))
            print(f"[{ts()}] === End OpenAI response debug ===\n", flush=True)

        if res.status_code != 200:
            raise Exception(f"OpenAI API error ({res.status_code}): {res.text}")

        if data is None:
            data = res.json()

        output = data.get("output") or []

        tool_calls = []
        for item in output:
            if item.get("type") != "function_call":
                continue

            args_raw = item.get("arguments", "{}")

            if isinstance(args_raw, dict):
                tool_input = args_raw
            else:
                try:
                    tool_input = json.loads(args_raw) if args_raw else {}
                except json.JSONDecodeError:
                    tool_input = {"_raw": args_raw}

            tool_calls.append(
                {
                    "id": item.get("id"),
                    "call_id": item.get("call_id"),
                    "name": item.get("name"),
                    "input": tool_input,
                }
            )

        extracted_text = self._extract_text(output)

        if DEBUG:
            print(f"\n[{ts()}] === Parsed OpenAI response output debug ===")
            print("response_id: " + data.get("id"))
            print("extracted_text:\n" + truncate(extracted_text or ""))
            print("tool_calls:\n" + truncate(debug_json(tool_calls)))
            print(f"[{ts()}] === End Parsed OpenAI response output debug ===\n", flush=True)

        return {
            "response_id": data.get("id"),
            "text": extracted_text,
            "tool_calls": tool_calls or None,
        }

    def _build_response_input(self, messages):
        input_items = []

        for message in messages:
            role = message.get("role")
            if role not in {"user", "assistant"}:
                continue

            content = message.get("content")
            if isinstance(content, str):
                text = content
            else:
                text = json.dumps(content, ensure_ascii=False)

            input_items.append({"role": role, "content": text})

        return input_items

    def _extract_text(self, output):
        texts = []

        for item in output:
            if item.get("type") != "message":
                continue

            for content in item.get("content") or []:
                if content.get("type") == "output_text":
                    text = content.get("text")
                    if text:
                        texts.append(text)

        return "".join(texts)
