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

    # Send a response back to the user
    for event in events:
        print(event)
        # Skip events without content (metadata, state updates, etc.)
        if "content" not in event:
            continue
        parts = event["content"].get("parts", [])
        for part in parts:
            print(part)
            if "text" in part:
                await msg.stream_token(part["text"])
    msg = convert_img_tags_to_chainlit_images(msg)
    message_history.append({"role": "assistant", "content": msg.content})
    await msg.update()
