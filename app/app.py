# app.py
import os
import asyncio
import logging
import io

import streamlit as st
from pypdf import PdfReader
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.messages import TextMessage, ModelClientStreamingChunkEvent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_ext.models.anthropic import AnthropicChatCompletionClient

# ─── Configure logging (optional) ─────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s %(name)s %(levelname)s %(message)s",
    level=logging.INFO,
)


# ─── Basic Authentication ─────────────────────────────────────────────────────
def check_password():
    """Returns `True` if the user had the correct password."""

    def password_entered():
        """Checks whether a password entered by the user is correct."""
        if st.session_state["password"] == st.secrets["password"]:
            st.session_state["password_correct"] = True
            del st.session_state["password"]  # don't store password
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        # First run, show input for password.
        st.text_input(
            "Password", type="password", on_change=password_entered, key="password"
        )
        return False
    elif not st.session_state["password_correct"]:
        # Password not correct, show input + error.
        st.text_input(
            "Password", type="password", on_change=password_entered, key="password"
        )
        st.error("😕 Password incorrect")
        return False
    else:
        # Password correct.
        return True

if not check_password():
    st.stop() # Do not continue if check_password is not True.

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
        with st.chat_message(self.display_name, avatar="🤖"):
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

# ─── Create our agents based on PRD ──────────────────────────────────────────
controller_agent = StreamlitAssistantAgent(
    agent_id="controller_agent",
    display_name="Controller",
    model_client=openai_client,
    system_message="You are a master controller. Your job is to manage the workflow between all other agents. You will take the initial CV and JD, delegate tasks to the appropriate agents, and ensure the final output is delivered.",
)

parser_agent = StreamlitAssistantAgent(
    agent_id="parser_agent",
    display_name="Input Parser",
    model_client=anthropic_client,
    system_message="You are an expert at extracting structured data from CVs and Job Descriptions. Convert the raw text into a clean JSON format, identifying key fields like 'skills', 'experience', 'education', and 'requirements'.",
)

matcher_agent = StreamlitAssistantAgent(
    agent_id="matcher_agent",
    display_name="CV-JD Matcher",
    model_client=openai_client,
    system_message="You are a sophisticated CV-JD matching engine. Compare the structured JSON from the CV and JD. Calculate a match percentage and provide detailed reasoning for both matches and mismatches. Focus on skills, experience years, and domain knowledge.",
)

report_agent = StreamlitAssistantAgent(
    agent_id="report_agent",
    display_name="Report Generator",
    model_client=anthropic_client,
    system_message="You are a professional report writer for HR. Take the matching analysis and generate a comprehensive, well-formatted report. The report should include an overall match score, sub-scores, highlights, and potential gaps or concerns.",
)

interview_agent = StreamlitAssistantAgent(
    agent_id="interview_agent",
    display_name="Interview Question Generator",
    model_client=openai_client,
    system_message="You are a technical interviewer. Based on the CV, JD, and match report, generate a bank of 3-7 insightful interview questions. The questions should be relevant to the role's requirements and the candidate's specific experience.",
)

technical_agent = StreamlitAssistantAgent(
    agent_id="technical_agent",
    display_name="Technical Reviewer",
    model_client=anthropic_client,
    system_message="You are a principal engineer. Add the interview questions related to the candidate's latest project to see if they have big picture and understanding high-level architecture. Review the generated interview questions for technical accuracy and relevance. If needed, add, remove, or modify questions to improve the quality of the question bank.",
)


# ─── Streamlit UI ──────────────────────────────────────────────────────────────
st.set_page_config(page_title="CVMatchPro", page_icon="📄")
st.title("CVMatchPro: AI-Powered CV Analysis")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Candidate CV")
    uploaded_cv = st.file_uploader(
        "Upload CV (PDF or TXT)", type=["pdf", "txt"], key="cv_uploader"
    )
    cv_text_area = st.text_area(
        "Or paste the CV text here:", height=280, key="cv_input"
    )

with col2:
    st.subheader("Job Description")
    jd_text = st.text_area(
        "Paste the Job Description here:", height=400, key="jd_input"
    )

if st.button("Analyze CV", key="analyze_button"):
    cv_text = ""
    # Prioritize uploaded file, but fall back to text area
    if uploaded_cv is not None:
        try:
            if uploaded_cv.type == "application/pdf":
                pdf_reader = PdfReader(io.BytesIO(uploaded_cv.read()))
                cv_text = "\n".join(page.extract_text() for page in pdf_reader.pages)
            else:
                cv_text = uploaded_cv.read().decode("utf-8")
        except Exception as e:
            st.error(f"Error reading file: {e}")
            cv_text = ""  # Ensure cv_text is empty on error

    # If no text from file, try the text area
    if not cv_text and cv_text_area:
        cv_text = cv_text_area

    if not cv_text or not jd_text:
        st.warning("Please provide both the CV and the Job Description.")
    else:
        # Echo the user's message
        with st.chat_message("user", avatar="🧑‍💻"):
            st.markdown("Orchestrating the analysis pipeline...")

        async def main():
            # 0. Controller starts the process
            initial_task = f"CV:\n```\n{cv_text}\n```\n\nJD:\n```\n{jd_text}\n```\n\nStart the CV analysis pipeline."
            async for _ in controller_agent.run_stream(task=initial_task):
                pass

            # 1. Parse Inputs
            st.subheader("1. Parsing Inputs...")
            parsed_task = f"CV:\n```\n{cv_text}\n```\n\nJD:\n```\n{jd_text}\n```\n\nParse both into a single structured JSON object."
            async for _ in parser_agent.run_stream(task=parsed_task):
                pass
            parsed_data = (await parser_agent.model_context.get_messages())[-1].content

            # 2. Match CV to JD
            st.subheader("2. Matching CV to Job Description...")
            match_task = f"Based on the following structured data, perform a match analysis:\n\n{parsed_data}"
            async for _ in matcher_agent.run_stream(task=match_task):
                pass
            match_analysis = (await matcher_agent.model_context.get_messages())[
                -1
            ].content

            # 3. Generate Report
            st.subheader("3. Generating Match Report...")
            report_task = f"Generate a detailed match report from this analysis:\n\n{match_analysis}"
            async for _ in report_agent.run_stream(task=report_task):
                pass

            # 4. Generate Interview Questions (if good match)
            st.subheader("4. Generating Interview Questions...")
            question_bank = ""
            if (
                "positive" in match_analysis.lower()
                or "strong match" in match_analysis.lower()
                or "70%" in match_analysis
                or "80%" in match_analysis
                or "90%" in match_analysis
            ):
                interview_task = f"Based on the CV, JD, and this report, create interview questions:\n\n{match_analysis}"
                async for _ in interview_agent.run_stream(task=interview_task):
                    pass
                question_bank = (await interview_agent.model_context.get_messages())[
                    -1
                ].content

                # 5. Technical Review of Questions
                st.subheader("5. Reviewing Interview Questions...")
                review_task = f"Review this question bank for technical accuracy and relevance. Modify or add questions if needed.\n\nQuestion Bank:\n{question_bank}"
                async for _ in technical_agent.run_stream(task=review_task):
                    pass
            else:
                st.info(
                    "Skipping interview question generation due to low match score."
                )

        # Run the main async function
        asyncio.run(main())
