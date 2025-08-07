# app.py
import os
import asyncio
import logging

import streamlit as st
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage, ModelClientStreamingChunkEvent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_ext.models.anthropic import AnthropicChatCompletionClient

# ─── Configure logging (optional) ─────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
    level=logging.INFO,
)


class StreamlitAssistantAgent(AssistantAgent):
    """
    A subclass of AssistantAgent that:
      - Uses a valid Python identifier as its `name` (agent_id)
      - Stores a separate `display_name` for UI labels
      - Streams its output into Streamlit chat widgets in real time
    """

    def __init__(
        self,
        agent_id: str,
        display_name: str,
        model_client,
        system_message: str,
    ):
        # model_client_stream=True enables on_messages_stream + run_stream()
        super().__init__(
            name=agent_id,
            model_client=model_client,
            system_message=system_message,
            model_client_stream=True,
        )
        self.display_name = display_name

    async def on_messages_stream(self, messages, cancellation_token):
        # Open one chat_message block for the assistant
        with st.chat_message("assistant"):
            placeholder = st.empty()
            content = ""
            # Inherit the base streaming behavior
            async for event in super().on_messages_stream(messages, cancellation_token):
                if isinstance(event, TextMessage):
                    # The full text of the assistant (pre-stream)
                    content = event.content
                elif isinstance(event, ModelClientStreamingChunkEvent):
                    # Append each new token
                    content += event.content
                else:
                    continue
                # Update UI with accumulated content
                placeholder.write(content)
                yield event


# ─── Initialize LLM clients ───────────────────────────────────────────────────
openai_client = OpenAIChatCompletionClient(
    model="gpt-4o", api_key=os.getenv("OPENAI_API_KEY")
)
anthropic_client = AnthropicChatCompletionClient(
    model="claude-3-7-sonnet-20250219", api_key=os.getenv("ANTHROPIC_API_KEY")
)

# ─── Create our agents with valid IDs ──────────────────────────────────────────
plan_agent = StreamlitAssistantAgent(
    agent_id="plan_agent",  # valid Python identifier :contentReference[oaicite:1]{index=1}
    display_name="Plan Agent",
    model_client=openai_client,
    system_message="You craft step-by-step coding plans.",
)
coder_agent = StreamlitAssistantAgent(
    agent_id="coder_agent",  # valid identifier
    display_name="Coder Agent",
    model_client=anthropic_client,
    system_message="You implement and refine Python code.",
)

# ─── Streamlit UI ──────────────────────────────────────────────────────────────
st.set_page_config(page_title="🔧 Streaming Multi-Agent Coding")
st.title("🔧 Multi-Agent Coding Challenge (Streaming)")

# Unique key for the text_area
challenge = st.text_area(label="Enter your coding challenge:", key="challenge_input")

if st.button("Run Challenge", key="run_button"):
    # Echo the user's message
    with st.chat_message("user"):
        st.markdown(challenge)

    # 1️⃣ Plan (streamed)
    async def main():
        # Use `async for` to consume the stream
        async for _ in plan_agent.run_stream(
            task=f"Create a step-by-step plan for this challenge:\n{challenge}"
        ):
            pass  # The agent's on_messages_stream handles UI updates

        # 2️⃣ Initial code (streamed)
        plan_text = (await plan_agent.model_context.get_messages())[-1].content
        async for _ in coder_agent.run_stream(
            task=f"Implement the above plan in Typescript:\n{plan_text}"
        ):
            pass

        # 3️⃣ Peer review & refinement (streamed)
        # async for _ in plan_agent.run_stream(
        #     task=(
        #         "Peer Review Round:\n"
        #         "Review this code and suggest improvements:\n"
        #         f"{(await coder_agent.model_context.get_messages())[-1].content}"
        #     )
        # ):
        # pass
        # review_text = (await plan_agent.model_context.get_messages())[-1].content
        # async for _ in coder_agent.run_stream(
        #     task=f"Refine the code based on these suggestions:\n{review_text}"
        # ):
        #     pass

        # 4️⃣ Final evaluation (streamed)
        async for _ in coder_agent.run_stream(
            task=(
                "Code Reviewer:\n"
                "1. Big-O time complexity\n"
                "2. Big-O space complexity\n"
                "3. Overall correctness and style\n"
            )
        ):
            pass

    # Run the main async function
    asyncio.run(main())

