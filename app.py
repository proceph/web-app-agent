import chainlit as cl
import vertexai
from vertexai import agent_engines
from uuid import uuid4
from dotenv import load_dotenv
import os
from bs4 import BeautifulSoup


load_dotenv()
project_id = os.environ["GOOGLE_CLOUD_PROJECT"]
location = os.environ["GOOGLE_CLOUD_LOCATION"]
display_name = os.environ.get("AGENT_DISPLAY_NAME")
resources_bucket = os.environ.get("RESOURCES_BUCKET")

vertexai.init(
    project=project_id,
    location=location,
    staging_bucket=resources_bucket,
)

# Get agent by display name or direct resource name
agent_resource_name = os.environ.get("AGENT_RESOURCE_NAME")
if not agent_resource_name:
    existing_engines = list(agent_engines.list(filter=f'display_name="{display_name}"'))
    if not existing_engines:
        raise ValueError(f"Agent '{display_name}' not found")
    agent_resource_name = existing_engines[0].resource_name
    print(f"Found agent: {agent_resource_name}")

agent = agent_engines.get(agent_resource_name)


@cl.password_auth_callback
def auth_callback(username: str, password: str):
    """
    Authenticate users with username and password.
    Returns a User object if authentication is successful, None otherwise.
    """
    # Get credentials from environment variables
    valid_username = os.environ.get("CHAINLIT_USERNAME", "admin")
    valid_password = os.environ.get("CHAINLIT_PASSWORD")

    if not valid_password:
        print("Warning: CHAINLIT_PASSWORD not set in environment variables")
        return None

    if username == valid_username and password == valid_password:
        return cl.User(
            identifier=username,
            metadata={"role": "user", "provider": "credentials"}
        )
    return None


def convert_img_tags_to_chainlit_images(msg):
    img_list = []
    soup = BeautifulSoup(msg.content, "html.parser")
    for img_tag in soup.find_all("img"):
        if img_tag.has_attr("src"):
            img = cl.Image(url=img_tag["src"], name="swatch", display="inline")
            img_list.append(img)
    msg.elements = img_list
    msg.content = soup.get_text()
    return msg


@cl.set_starters
async def set_starters():
    return [
        cl.Starter(
            label="Agent product check help",
            message="Tell me about you",
            icon="/public/swatches.svg",
        )
    ]


@cl.on_chat_start
def on_chat_start():
    print("A new chat session has started!")
    user_id = "user"
    session_details = agent.create_session(user_id=user_id)
    cl.user_session.set("user_id", user_id)
    cl.user_session.set("session_id", session_details["id"])
    cl.user_session.set(
        "message_history",
        [{"role": "system", "content": "You are a helpful assistant."}],
    )


@cl.on_message
async def main(message: cl.Message):
    message_history = cl.user_session.get("message_history")
    message_history.append({"role": "user", "content": message.content})

    # Create a new session for each request
    user_id = cl.user_session.get("user_id")
    session_details = agent.create_session(user_id=user_id)
    session_id = session_details["id"]
    cl.user_session.set("session_id", session_id)

    events = agent.stream_query(
        user_id=user_id,
        session_id=session_id,
        message=message.content,
    )

    msg = cl.Message(content="")
    await msg.send()  # Send empty message first to enable streaming

    # Track active steps for nested tool calls
    active_steps = {}

    # Process all events including tool calls
    for event in events:
        print(f"Event received: {event}")

        author = event.get("author", "")
        content = event.get("content", {})
        parts = content.get("parts", []) if content else []

        for part in parts:
            # Handle function calls (tool invocations)
            if "function_call" in part:
                func_call = part["function_call"]
                func_name = func_call.get("name", "unknown_tool")
                func_args = func_call.get("args", {})

                # Create a step for this tool call
                step = cl.Step(name=func_name, type="tool")
                step.input = str(func_args)
                await step.send()
                active_steps[func_name] = step

            # Handle function responses (tool results)
            elif "function_response" in part:
                func_response = part["function_response"]
                func_name = func_response.get("name", "unknown_tool")
                response_data = func_response.get("response", {})

                # Update the corresponding step with the result
                if func_name in active_steps:
                    step = active_steps[func_name]
                    step.output = str(response_data)[:1000]  # Limit output size
                    await step.update()
                    del active_steps[func_name]
                else:
                    # Create a new step if we don't have one
                    step = cl.Step(name=f"{func_name} (result)", type="tool")
                    step.output = str(response_data)[:1000]
                    await step.send()

            # Handle text content (final response)
            elif "text" in part:
                await msg.stream_token(part["text"])

        # Handle events with author but no parts (status updates)
        if author and not parts:
            # Show agent thinking/processing status
            if author not in ["user"]:
                thinking_step = cl.Step(name=f"Agent: {author}", type="run")
                thinking_step.output = "Processing..."
                await thinking_step.send()

    msg = convert_img_tags_to_chainlit_images(msg)
    message_history.append({"role": "assistant", "content": msg.content})
    await msg.update()
