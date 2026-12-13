"""
AI Virtual Try-On Stylist — a hireable Fetch.ai uAgent.

What it does
------------
Acts as a personal stylist other agents (or shoppers chatting via ASI:One)
can hire: send a chat message describing the person and the occasion
(e.g. "I'm 30, going to a beach wedding in June, budget look, hate heels")
and it replies with a concrete outfit recommendation plus a deep link into
the AI Virtual Try-On studio (https://pyf1014.cv/studio) where the look can
be rendered on the user's own photo.

It also exposes a structured protocol (TryOnStyleRequest ->
TryOnStyleResponse) so shopping/seller agents can call it programmatically.

How it runs
-----------
* Agentverse Hosted Agent (recommended): paste this whole file into the
  Build editor of a Blank/Skeleton agent and click Start. Agentverse
  injects ASI1_BASE_URL / ASI1_API_KEY into hosted agents, so the LLM
  styling path works with no key of your own. If those variables are
  absent, the agent falls back to a built-in rule-based stylist — it
  never crashes for lack of a key.
* Locally: `pip install -r requirements.txt && python agent.py`
  (optionally set ASI1_API_KEY / ASI1_BASE_URL yourself).

No secrets are stored in this file.
"""

import os
import re
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Model, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    EndSessionContent,
    TextContent,
    chat_protocol_spec,
)

STUDIO_URL = "https://pyf1014.cv/studio"
HOME_URL = "https://pyf1014.cv"

SYSTEM_PROMPT = (
    "You are the AI Virtual Try-On stylist, a hireable agent for the live "
    "app at pyf1014.cv. A user (or another agent acting for a shopper) "
    "describes a person and an occasion. Reply with: (1) one concrete "
    "outfit recommendation — pieces, colours, shoes, one accessory; "
    "(2) why it fits the occasion and the person; (3) a short line "
    f"inviting them to render it on their own photo at {STUDIO_URL} — "
    "upload a photo, pick a similar outfit from the 3,562-set costume "
    "library, and generate. Keep it under 180 words. If the request is "
    "not about clothing or styling, politely say styling is what you do "
    "and ask for the occasion."
)

# ---------------------------------------------------------------------------
# Optional ASI:One LLM client (injected by Agentverse for hosted agents)
# ---------------------------------------------------------------------------

_client = None
try:
    from openai import OpenAI

    _base_url = os.environ.get("ASI1_BASE_URL")
    _api_key = os.environ.get("ASI1_API_KEY")
    if _base_url and _api_key:
        _client = OpenAI(base_url=_base_url, api_key=_api_key)
except Exception:  # openai not installed / env missing -> rule-based mode
    _client = None


# ---------------------------------------------------------------------------
# Rule-based fallback stylist (works with zero keys, zero cost)
# ---------------------------------------------------------------------------

_OCCASION_RULES = [
    (r"wedding|婚礼|结婚",
     "a midi wrap dress in dusty blue or sage, nude block heels, and a "
     "small pearl earring set",
     "Wrap silhouettes flatter most body types, the muted palette reads "
     "festive without upstaging the couple, and block heels survive a "
     "full day of standing and dancing."),
    (r"interview|job|面试|求职",
     "a navy single-breasted blazer, white oxford shirt, charcoal tapered "
     "trousers, and clean minimal sneakers or loafers",
     "Navy + white signals competence without stiffness; tapered "
     "trousers keep it modern, and the shoes decide how formal the room "
     "reads you."),
    (r"date|dinner|约会|晚餐",
     "a black fitted knit top, straight-leg dark jeans, ankle boots, and "
     "one statement accessory (gold hoops or a slim watch)",
     "Dark, fitted, and simple reads confident in low light; one "
     "statement piece gives the eye somewhere to land."),
    (r"beach|summer|holiday|海滩|夏天|度假",
     "a linen shirt in sand or white, tailored shorts, espadrilles, and "
     "sunglasses",
     "Linen breathes in heat and photographs beautifully; the neutral "
     "palette works from beach to beach-bar dinner."),
    (r"gym|yoga|workout|run|健身|瑜伽|运动",
     "a high-support seamless set in deep green or burgundy, white "
     "trainers, and a cropped zip layer for warm-up",
     "Seamless sets move with you and look intentional in mirror "
     "photos; a layer covers the trip to and from the studio."),
    (r"party|club|birthday|派对|生日",
     "a satin slip dress or a sequin top with black tailored trousers, "
     "strappy heels, and a mini shoulder bag",
     "One light-catching piece is enough — everything else stays quiet "
     "so the photos pop."),
    (r"office|work|通勤|上班",
     "a soft-shoulder blazer, fine-knit tee, pleated wide-leg trousers, "
     "and loafers",
     "It reads polished on video calls and stays comfortable through a "
     "full desk day."),
]


def rule_based_style(request: str) -> str:
    text = request.lower()
    for pattern, outfit, why in _OCCASION_RULES:
        if re.search(pattern, text):
            return (
                f"For that, I'd style you in {outfit}. {why}\n\n"
                f"See it on yourself before you buy: upload one photo at "
                f"{STUDIO_URL}, pick a similar outfit from our 3,562-set "
                f"costume library, and generate your try-on in seconds."
            )
    return (
        "Tell me the occasion (wedding, interview, date night, beach "
        "holiday, gym…) and anything about your style or constraints, "
        "and I'll put together a concrete outfit. Meanwhile, you can "
        f"browse 3,562 outfit sets and try any of them on your own "
        f"photo at {HOME_URL}."
    )


def style_reply(request: str) -> str:
    """LLM styling when ASI:One is available, rule-based otherwise."""
    if _client is not None:
        try:
            r = _client.chat.completions.create(
                model="asi1",
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": request},
                ],
                max_tokens=512,
            )
            text = str(r.choices[0].message.content).strip()
            if text:
                if STUDIO_URL not in text:
                    text += f"\n\nRender it on your photo: {STUDIO_URL}"
                return text
        except Exception:
            pass  # fall through to the rule-based stylist
    return rule_based_style(request)


# ---------------------------------------------------------------------------
# Agent + protocols
# ---------------------------------------------------------------------------

# No-arg Agent() is the Agentverse Hosted Agent form; the platform supplies
# identity/address. Locally it also works (address printed at startup).
agent = Agent()

chat_protocol = Protocol(spec=chat_protocol_spec)


def create_text_chat(text: str, end_session: bool = False) -> ChatMessage:
    content = [TextContent(type="text", text=text)]
    if end_session:
        content.append(EndSessionContent(type="end-session"))
    return ChatMessage(
        timestamp=datetime.now(timezone.utc), msg_id=uuid4(), content=content
    )


@chat_protocol.on_message(ChatMessage)
async def handle_chat(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id,
        ),
    )
    text = msg.text()
    if not text:
        return
    ctx.logger.info(f"Styling request from {sender}: {text[:120]}")
    await ctx.send(sender, create_text_chat(style_reply(text)))


@chat_protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass  # read receipts only; nothing to do


agent.include(chat_protocol, publish_manifest=True)


# Structured protocol for agent-to-agent hiring -----------------------------

class TryOnStyleRequest(Model):
    """A shopping/seller agent hiring the stylist programmatically."""

    person: str  # e.g. "woman, 30s, prefers modest fits"
    occasion: str  # e.g. "beach wedding, June, outdoor"
    constraints: str = ""  # e.g. "budget look, no heels"


class TryOnStyleResponse(Model):
    recommendation: str
    studio_url: str
    home_url: str


style_protocol = Protocol(name="VirtualTryOnStylist", version="1.0.0")


@style_protocol.on_message(TryOnStyleRequest, replies=TryOnStyleResponse)
async def handle_style_request(
    ctx: Context, sender: str, msg: TryOnStyleRequest
):
    request = (
        f"Person: {msg.person}. Occasion: {msg.occasion}. "
        f"Constraints: {msg.constraints or 'none'}."
    )
    ctx.logger.info(f"Structured styling request from {sender}")
    await ctx.send(
        sender,
        TryOnStyleResponse(
            recommendation=style_reply(request),
            studio_url=STUDIO_URL,
            home_url=HOME_URL,
        ),
    )


agent.include(style_protocol, publish_manifest=True)


@agent.on_event("startup")
async def startup(ctx: Context):
    mode = "ASI:One LLM" if _client is not None else "rule-based fallback"
    ctx.logger.info(
        f"AI Virtual Try-On Stylist up ({mode}). "
        f"Address: {agent.address}. Studio: {STUDIO_URL}"
    )


if __name__ == "__main__":
    agent.run()
