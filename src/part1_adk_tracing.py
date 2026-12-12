"""CP1 — Khởi động: trace một agent Google ADK lên Langfuse qua OpenTelemetry (slide §4).

Dựa trên Langfuse Cookbook "Observability for Google ADK":
https://colab.research.google.com/github/langfuse/langfuse-docs/blob/main/cookbook/integration_google_adk.ipynb

Chạy từ thư mục gốc repo (cần LANGFUSE_* và key của provider trong .env):
    python src/part1_adk_tracing.py

Gemini: ADK_PROVIDER=gemini, GOOGLE_API_KEY, GEMINI_MODEL.
OpenAI: ADK_PROVIDER=openai, OPENAI_API_KEY, OPENAI_MODEL (mặc định gpt-4.1-mini).
Cài adapter OpenAI bằng: pip install 'google-adk[openai]'.
Nếu không đặt ADK_PROVIDER, tự chọn OpenAI khi đã có OPENAI_API_KEY hợp lệ.
"""

import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from lab.config import student_id

REPO_ROOT = Path(__file__).resolve().parents[1]
PLACEHOLDERS = {"", "...", "pk-lf-...", "sk-lf-..."}


def todo_missing(todo: str) -> None:
    sys.exit(f"[{todo}] chưa hoàn thành — xem CHECKPOINTS.md (CP1).")


def say_hello() -> dict:
    # Có thể đổi nội dung lời chào để kiểm tra tool output trên Langfuse Trace
    return {"greeting": "Hello Langfuse 👋"}


async def run_part1_google_adk(langfuse) -> None:
    from google.adk.agents import Agent
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.adk.workflow import Workflow
    from google.genai import types
    from langfuse import Langfuse, propagate_attributes
    from openinference.instrumentation.google_adk import GoogleADKInstrumentor

    print("\n=== Part 1: Google ADK + Langfuse ===")
    provider = os.environ.get("ADK_PROVIDER", "").strip().lower()
    if not provider:
        provider = "openai" if os.environ.get("OPENAI_API_KEY", "").strip() not in PLACEHOLDERS else "gemini"
    if provider == "openai":
        from google.adk.integrations.openai import OpenAILlm

        llm_model = OpenAILlm(model=os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"))
    else:
        llm_model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash")

    # TODO 2 (Checkpoint 2): Kích hoạt OpenTelemetry instrumentation cho Google ADK
    # để tự động ghi nhận và gửi spans về Langfuse.
    GoogleADKInstrumentor().instrument()  # <-- Kích hoạt spans cho ADK
    if not GoogleADKInstrumentor().is_instrumented_by_opentelemetry:
        todo_missing("TODO 2")

    # TODO 3 (Checkpoint 2): Hoàn thiện `hello_agent`: instruction yêu cầu agent luôn chào
    # bằng tool `say_hello`, và đăng ký tool đó vào `tools`.
    agent = Agent(
        name="hello_agent",
        model=llm_model,
        instruction="Always call say_hello to greet the user. Reply with the greeting returned by the tool.",  # <--
        tools=[say_hello],  # <-- Đăng ký tool chào
    )
    if not agent.instruction or say_hello not in agent.tools:
        todo_missing("TODO 3")

    APP_NAME = "hello_app"
    USER_ID = student_id()  # MSSV trong student.yaml -> lọc trace của bạn theo user trên Langfuse
    SESSION_ID = "demo-session"

    session_service = InMemorySessionService()
    await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)

    runner = Runner(agent=agent, app_name=APP_NAME, session_service=session_service)
    user_msg = types.Content(role="user", parts=[types.Part(text="hi")])

    # Example 1: Hello world agent with a tool call
    print("\n--- Example 1: Hello world agent with a tool call ---")
    for event in runner.run(user_id=USER_ID, session_id=SESSION_ID, new_message=user_msg):
        if event.is_final_response():
            if event.content and event.content.parts:
                print(event.content.parts[0].text)
            elif event.error_message:
                print(f"Agent error: {event.error_message}")

    # Example 2: Named and filterable traces (cần run_async để giữ OTel context)
    print("\n--- Example 2: Named and filterable traces ---")
    SESSION_ID_2 = "demo-session-2"
    await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID_2)

    # TODO 4 (Checkpoint 3): Đặt tên trace, tags và metadata bằng `propagate_attributes(...)`
    # theo đúng giá trị trong CHECKPOINTS.md. Vòng lặp bên dưới đã dùng `runner.run_async()`.
    trace_name = "hello-agent-request"  # <--
    tags = ["google-adk", "cookbook"]  # <--
    metadata = {"example": "named-trace"}  # <--
    if not (trace_name and tags and metadata):
        todo_missing("TODO 4")

    with (propagate_attributes(trace_name=trace_name, tags=tags, metadata=metadata),
          langfuse.start_as_current_observation(as_type="span", name=trace_name)):
        async for event in runner.run_async(user_id=USER_ID, session_id=SESSION_ID_2, new_message=user_msg):
            if event.is_final_response():
                if event.content and event.content.parts:
                    print(event.content.parts[0].text)
                elif event.error_message:
                    print(f"Agent error: {event.error_message}")

    # Example 3: Multi-agent pipeline with Workflow
    print("\n--- Example 3: Multi-agent pipeline with Workflow ---")
    # TODO 5 (Checkpoint 4): Hoàn thiện workflow `researcher -> writer`:
    # - `researcher` lưu kết quả vào session state qua `output_key`.
    # - `writer` đọc lại giá trị đó qua placeholder trong instruction.
    # - Nối hai agent chạy tuần tự trong `Workflow(edges=...)`.
    researcher = Agent(
        name="researcher",
        model=llm_model,
        instruction="Gather two short facts about the topic. Reply in two bullet points.",
        output_key="research_facts",  # <-- Kết quả trong session state
    )
    writer = Agent(
        name="writer",
        model=llm_model,
        instruction="Write a single friendly sentence summarizing: {research_facts}",  # <--
    )
    pipeline = Workflow(
        name="research_pipeline",
        edges=[("START", researcher), (researcher, writer)],  # <-- START -> researcher -> writer
    )
    if not researcher.output_key or f"{{{researcher.output_key}}}" not in writer.instruction or not pipeline.edges:
        todo_missing("TODO 5")

    PIPELINE_SESSION_ID = "pipeline-session"
    await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=PIPELINE_SESSION_ID)
    pipeline_runner = Runner(agent=pipeline, app_name=APP_NAME, session_service=session_service)

    # Có thể đổi chủ đề tìm hiểu tại đây
    topic = types.Content(role="user", parts=[types.Part(text="The Langfuse platform")])
    with (propagate_attributes(trace_name="research-pipeline", tags=["google-adk", "multi-agent"]),
          langfuse.start_as_current_observation(as_type="span", name="research-pipeline")):
        async for event in pipeline_runner.run_async(
            user_id=USER_ID, session_id=PIPELINE_SESSION_ID, new_message=topic
        ):
            if event.is_final_response() and event.content and event.content.parts:
                print(f"[{event.author}]", event.content.parts[0].text)

    # Example 4: Score traces with user feedback
    print("\n--- Example 4: Score traces with user feedback ---")
    # TODO 6 (Checkpoint 5): Tạo trước một trace id bằng API của class `Langfuse`
    # để gắn trace thực thi agent với score ở TODO 7.
    predefined_trace_id = Langfuse.create_trace_id()  # <-- Dùng chung cho span và score
    if predefined_trace_id is None:
        todo_missing("TODO 6")

    SCORED_SESSION_ID = "scored-session"
    await session_service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=SCORED_SESSION_ID)

    final_response = None
    with langfuse.start_as_current_observation(
        as_type="span",
        name="adk-request",
        trace_context={"trace_id": predefined_trace_id},
    ) as span:
        span.update(input="hi")
        async for event in runner.run_async(user_id=USER_ID, session_id=SCORED_SESSION_ID, new_message=user_msg):
            if event.is_final_response() and event.content and event.content.parts:
                final_response = event.content.parts[0].text
                print(final_response)
                span.update(output=final_response)

    # Ví dụ: được kích hoạt khi người dùng bấm thumbs-up trong ứng dụng
    # TODO 7 (Checkpoint 5): Gửi score phản hồi người dùng bằng `langfuse.create_score(...)`
    # gắn đúng `predefined_trace_id`; tên, giá trị, kiểu và comment theo CHECKPOINTS.md.
    if final_response is not None:
        langfuse.create_score(  # <-- Score đúng trace đã tạo trước
            trace_id=predefined_trace_id, name="user-feedback", value=1,
            data_type="NUMERIC", comment="The answer was helpful.",
        )
    print(f"Scored trace_id: {predefined_trace_id}")


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(REPO_ROOT / ".env")
    provider = os.environ.get("ADK_PROVIDER", "").strip().lower()
    if not provider:
        provider = "openai" if os.environ.get("OPENAI_API_KEY", "").strip() not in PLACEHOLDERS else "gemini"
    if provider not in {"gemini", "openai"}:
        sys.exit("ADK_PROVIDER phải là gemini hoặc openai.")
    provider_key = "OPENAI_API_KEY" if provider == "openai" else "GOOGLE_API_KEY"
    missing = [k for k in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_BASE_URL", provider_key)
               if os.environ.get(k, "").strip() in PLACEHOLDERS]
    if missing:
        sys.exit(f"Thiếu biến môi trường: {', '.join(missing)} -> điền vào {REPO_ROOT / '.env'}")

    from langfuse import get_client

    langfuse = get_client()
    if not langfuse.auth_check():
        sys.exit("Authentication failed. Kiểm tra LANGFUSE_PUBLIC_KEY / LANGFUSE_SECRET_KEY / LANGFUSE_BASE_URL.")
    print("Langfuse client is authenticated and ready!")
    try:
        asyncio.run(run_part1_google_adk(langfuse))
    finally:
        langfuse.flush()


if __name__ == "__main__":
    main()
