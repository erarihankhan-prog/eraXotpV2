#!/usr/bin/env python3
"""
Firebase SMS Dashboard Bot — FINAL
- Multi-Firebase (40)
 - Force Join verification
- Referral System (1 refer = 3 hours)
- Channel leave → referrer access revoke
- Admin unlimited access
- Admin Gift Access (single user / all users)
"""

import os
import re
import json
import time
import asyncio
import logging
import gc
import inspect
import random
import unicodedata
from html import escape as html_escape
from collections import Counter
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List, Tuple, Set
from urllib.parse import quote, urlsplit, urlunsplit

import aiohttp
from telegram import (
    Bot,
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    CopyTextButton,
    MessageEntity,
)
from telegram.error import BadRequest
from telegram.request import HTTPXRequest
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ChatMemberHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# Telegram premium custom emojis (IDs supplied by the bot owner).
CUSTOM_EMOJI_IDS = {
    '♾️': '6172458897362653921', '⚡️': '6053061091456457277',
    '👤': '5316887736823591263', '💬': '6052964261418769099',
    '📱': '5850292279503228917', '⌛': '6053323501073341449',
    '🕐': '6242308461598610637',
    '📊': '6053234303192537471', '🔜': '6339037614800117523',
    '🤖': '6131812903126312195', '✅': '6267008582294705964',
    '🔗': '5206304887435986872', '👋': '6095851644468072524',
    '✴️': '5274267857222383550', '🌸': '6276141744350302569',
    '🎁': '6269369495752545904', '👇': '6222198028854367391',
    '🚀': '6116410519042660244', '⚙️': '6053063247530039664',
    '🛠️': '5462921117423384478', '🔐': '5316522278056399236',
    '🧮': '5303214794336125778', '⚠️': '6267039884016358504',
    '📌': '6052991826518873591', '🔒': '6052921672523061549',
    '❌': '6052869226677410910', '🛒': '5792174177918134715',
    '🇮🇳': '6091395444099782625', '💵': '6053104294532487625',
    '🔙': '6145585518919816182', '📦': '6129468551062366032',
    '🗑': '6237732272728971884', '➕': '5206699723779508784',
    '🔴': '5803125257896205377', '🟢': '5838992113173272438',
    '💰': '6267068789146260253', '📸': '6271791161522787946',
    '⭐': '6266969287638913443', '💳': '6019224342666157570',
    '✍️': '5197269100878907942', '⏱': '6239868537922394674',
    '🚫': '6052902989415324360', '📢': '6143344362035090821',
    '🏠': '5416041192905265756', '👥': '5453957997418004470',
    '🔥': '6053163053980063912', '🔄': '6339131232202267111',
    '◀️': '6138426315243524571', '📃': '5965038906410800530',
    '▶️': '6053128350644311646', '✉️': '6053193097276298985',
    '⛔️': '6053376986301078841', '👁': '6264961759795221684',
    '🔎': '5258396243666681152', '📞': '6093587384954262033',
    '🎲': '5260547274957672345', '📡': '6048749957903555159',
    '🔋': '5316759424675625024', '🎉': '6267117038808870117',
    '⭐️': '6053319588358133439', '💎': '6264791387032523779',
    '🔍': '6053117952528493140', '🆔': '5888781182249738113',
    '〰️': '5301275719681190738', '🔑': '5809915618371050638',
    '➖': '6120775833608001118', '📀': '5462956611033117422',
    '🌐': '6339280615459789282', '👛': '5357123733481883453',
    '📤': '5445355530111437729', '🔔': '6053142399482339205',
    '✨': '6285088169817805553', '🔓': '5465443379917629504',
    '📭': '5352896944496728039',
}
# Variant aliases found in this source; only aliases present in the supplied list are used.
CUSTOM_EMOJI_IDS.update({
    '⚡': CUSTOM_EMOJI_IDS['⚡️'],
    '🛠': CUSTOM_EMOJI_IDS['🛠️'],
    '🗑️': CUSTOM_EMOJI_IDS['🗑'],
    '⏱️': CUSTOM_EMOJI_IDS['⏱'],
    '⛔': CUSTOM_EMOJI_IDS['⛔️'],
})

# User-confirmed replacements for source emojis that had no matching ID.
CUSTOM_EMOJI_REPLACEMENTS = {
    '🕒': ('🔜', '5440621591387980068'),
    '⏳': ('⌛', '6053323501073341449'),
    '📋': ('✍️', '5197269100878907942'),
    '📄': ('📃', '5965038906410800530'),
    '📩': ('✉️', '5454113432284446338'),
    '📶': ('📞', '5319164022245832659'),
    '📨': ('✉️', '6053193097276298985'),
    '💾': ('📀', '5462956611033117422'),
}
CUSTOM_EMOJI_IDS.update({source: custom_id for source, (_, custom_id) in CUSTOM_EMOJI_REPLACEMENTS.items()})

_CUSTOM_EMOJI_MATCH_KEYS = tuple(sorted(CUSTOM_EMOJI_IDS, key=len, reverse=True))


def _match_custom_emoji(text: str, start: int = 0):
    """Return (source symbol, displayed fallback, custom emoji ID) at start."""
    for source_symbol in _CUSTOM_EMOJI_MATCH_KEYS:
        if text.startswith(source_symbol, start):
            replacement = CUSTOM_EMOJI_REPLACEMENTS.get(source_symbol)
            if replacement:
                return source_symbol, replacement[0], replacement[1]
            return source_symbol, source_symbol, CUSTOM_EMOJI_IDS[source_symbol]
    return None

def _custom_emoji_entities(text: str):
    """Return replacement text and explicit entities with UTF-16 offsets/lengths."""
    output = []
    entities = []
    index = 0
    utf16_offset = 0
    while index < len(text):
        match = _match_custom_emoji(text, index)
        if not match:
            char = text[index]
            output.append(char)
            utf16_offset += len(char.encode('utf-16-le')) // 2
            index += 1
            continue
        source_symbol, display_symbol, custom_id = match
        output.append(display_symbol)
        display_length = len(display_symbol.encode('utf-16-le')) // 2
        entities.append(MessageEntity(
            type=MessageEntity.CUSTOM_EMOJI,
            offset=utf16_offset,
            length=display_length,
            custom_emoji_id=custom_id,
        ))
        utf16_offset += display_length
        index += len(source_symbol)
    return ''.join(output), entities

def _replace_fallback_symbols(text: str) -> str:
    """Substitute selected source emojis with their user-approved fallback glyphs."""
    chunks = []
    index = 0
    while index < len(text):
        match = _match_custom_emoji(text, index)
        if not match:
            chunks.append(text[index])
            index += 1
            continue
        source_symbol, display_symbol, _ = match
        chunks.append(display_symbol)
        index += len(source_symbol)
    return ''.join(chunks)


def _replace_text_with_custom_tags(text: str, *, escape_plain: bool = False) -> str:
    """Replace source symbols with custom-emoji HTML tags and the chosen fallback glyph."""
    chunks = []
    cursor = 0
    index = 0
    while index < len(text):
        match = _match_custom_emoji(text, index)
        if not match:
            index += 1
            continue
        source_symbol, display_symbol, custom_id = match
        plain = text[cursor:index]
        chunks.append(html_escape(plain, quote=False) if escape_plain else plain)
        chunks.append(f'<tg-emoji emoji-id="{custom_id}">{display_symbol}</tg-emoji>')
        index += len(source_symbol)
        cursor = index
    tail = text[cursor:]
    chunks.append(html_escape(tail, quote=False) if escape_plain else tail)
    return ''.join(chunks)

def _inject_html_custom_emojis(text: str):
    """Inject custom-emoji tags into HTML text nodes, excluding code/pre contexts."""
    parts = re.split(r'(<[^>]*>)', text)
    changed = False
    stack = []
    output = []
    tag_re = re.compile(r'^<\s*(/?)\s*([a-zA-Z0-9-]+)\b[^>]*>$', re.DOTALL)
    for part in parts:
        if not part:
            continue
        if part.startswith('<') and part.endswith('>'):
            output.append(part)
            tag_match = tag_re.match(part)
            if tag_match:
                closing, name = tag_match.group(1), tag_match.group(2).lower()
                if name in {'code', 'pre', 'tg-emoji'}:
                    if closing:
                        for pos in range(len(stack) - 1, -1, -1):
                            if stack[pos] == name:
                                del stack[pos:]
                                break
                    elif not part.rstrip().endswith('/>'):
                        stack.append(name)
            continue
        if any(name in {'code', 'pre', 'tg-emoji'} for name in stack):
            output.append(part)
            continue
        replaced = _replace_text_with_custom_tags(part)
        changed = changed or replaced != part
        output.append(replaced)
    return ''.join(output), changed


def _render_legacy_markdown(text: str) -> str:
    """Render the bot's simple Telegram legacy Markdown into equivalent HTML."""
    def find_close(value, marker, start):
        pos = start
        while True:
            pos = value.find(marker, pos)
            if pos < 0:
                return -1
            backslashes = 0
            j = pos - 1
            while j >= 0 and value[j] == '\\':
                backslashes += 1
                j -= 1
            if backslashes % 2 == 0:
                return pos
            pos += len(marker)

    def render(value):
        output = []
        plain = []
        def flush_plain():
            if plain:
                output.append(_replace_text_with_custom_tags(''.join(plain), escape_plain=True))
                plain.clear()
        i = 0
        while i < len(value):
            if value.startswith('\\', i) and i + 1 < len(value):
                plain.append(value[i + 1])
                i += 2
                continue
            if value.startswith('```', i):
                end = find_close(value, '```', i + 3)
                if end >= 0:
                    flush_plain()
                    output.append('<pre>' + html_escape(value[i + 3:end], quote=False) + '</pre>')
                    i = end + 3
                    continue
            if value[i] == '`':
                end = find_close(value, '`', i + 1)
                if end >= 0:
                    flush_plain()
                    output.append('<code>' + html_escape(value[i + 1:end], quote=False) + '</code>')
                    i = end + 1
                    continue
            if value[i] == '[':
                close_label = find_close(value, ']', i + 1)
                if close_label >= 0 and value.startswith('(', close_label + 1):
                    close_url = find_close(value, ')', close_label + 2)
                    if close_url >= 0:
                        url = value[close_label + 2:close_url]
                        flush_plain()
                        output.append('<a href="' + html_escape(url, quote=True) + '">' + render(value[i + 1:close_label]) + '</a>')
                        i = close_url + 1
                        continue
            marker = '*' if value[i] == '*' else '_' if value[i] == '_' else None
            if marker:
                end = find_close(value, marker, i + 1)
                if end > i + 1:
                    flush_plain()
                    tag = 'b' if marker == '*' else 'i'
                    output.append(f'<{tag}>' + render(value[i + 1:end]) + f'</{tag}>')
                    i = end + 1
                    continue
            plain.append(value[i])
            i += 1
        flush_plain()
        return ''.join(output)

    return render(text)


def _prepare_custom_keyboard(reply_markup, *, use_icons: bool = True):
    """Clone an inline keyboard with custom icons or safe replacement-glyph fallback labels."""
    rows = getattr(reply_markup, 'inline_keyboard', None)
    if rows is None:
        return reply_markup, False
    signature = inspect.signature(InlineKeyboardButton.__init__).parameters
    prepared_rows = []
    changed = False
    try:
        for row in rows:
            prepared_row = []
            for button in row:
                data = button.to_dict()
                label = data.get('text')
                match = _match_custom_emoji(label, 0) if isinstance(label, str) else None
                if not match:
                    prepared_row.append(button)
                    continue
                source_symbol, display_symbol, custom_id = match
                if use_icons:
                    remaining_label = label[len(source_symbol):]
                    if remaining_label[:1].isspace():
                        remaining_label = remaining_label[1:]
                    data['text'] = remaining_label
                    api_kwargs = {k: v for k, v in getattr(button, 'api_kwargs', {}).items() if k not in data}
                    kwargs = {}
                    for key, value in data.items():
                        if key == 'api_kwargs':
                            api_kwargs.update(value or {})
                        elif key in signature and key not in {'self', 'api_kwargs'}:
                            kwargs[key] = value
                        else:
                            api_kwargs[key] = value
                    if 'icon_custom_emoji_id' in signature:
                        kwargs['icon_custom_emoji_id'] = custom_id
                    else:
                        api_kwargs['icon_custom_emoji_id'] = custom_id
                    if api_kwargs and 'api_kwargs' in signature:
                        kwargs['api_kwargs'] = api_kwargs
                    prepared_row.append(InlineKeyboardButton(**kwargs))
                    changed = True
                else:
                    data['text'] = display_symbol + label[len(source_symbol):]
                    if data['text'] == label:
                        prepared_row.append(button)
                        continue
                    prepared_row.append(InlineKeyboardButton(**data))
                    changed = True
            prepared_rows.append(prepared_row)
        if not changed:
            return reply_markup, False
        return InlineKeyboardMarkup(prepared_rows), True
    except Exception:
        # If this PTB version cannot serialize an icon field, keep the original keyboard.
        return reply_markup, False

def _is_custom_emoji_api_error(error: Exception) -> bool:
    message = str(error).lower()
    return any(part in message for part in (
        'custom emoji', 'custom_emoji', 'premium', 'entity', 'entities',
        'icon_custom_emoji_id',
    ))


class CustomEmojiBot(Bot):
    """Bot subclass adding mapped entities/icons and retrying without them if Telegram rejects them."""
    async def _call_with_custom_emojis(self, method, args, kwargs,
                                       text_parameter: str, entities_parameter: str):
        signature = inspect.signature(method)
        bound = signature.bind_partial(*args, **kwargs)
        original_arguments = dict(bound.arguments)
        text = bound.arguments.get(text_parameter)
        changed = False
        if isinstance(text, str):
            parse_mode = bound.arguments.get('parse_mode')
            mode = str(parse_mode).lower() if parse_mode is not None else ''
            existing_entities = list(bound.arguments.get(entities_parameter) or [])
            if existing_entities and mode:
                prepared_text, text_changed = text, False
            elif mode == 'html':
                prepared_text, text_changed = _inject_html_custom_emojis(text)
                if text_changed:
                    bound.arguments[text_parameter] = prepared_text
            elif mode == 'markdown':
                rendered = _render_legacy_markdown(text)
                if rendered != text and re.search(r'<tg-emoji\b', rendered):
                    bound.arguments[text_parameter] = rendered
                    bound.arguments['parse_mode'] = 'HTML'
                    text_changed = True
                else:
                    text_changed = False
            elif mode in {'markdownv2', 'markdown_v2'}:
                # Telegram's MarkdownV2 custom emoji syntax creates a CUSTOM_EMOJI entity.
                def markdown_v2_replace(value):
                    out=[]; i=0; last=0
                    while i < len(value):
                        match=_match_custom_emoji(value,i)
                        if match:
                            source_symbol, display_symbol, custom_id=match
                            out.append(value[last:i])
                            out.append(f'![](' + f'tg://emoji?id={custom_id}' + ')')
                            i += len(source_symbol); last=i
                        else:
                            i += 1
                    out.append(value[last:])
                    return ''.join(out), ''.join(out) != value
                prepared_text, text_changed = markdown_v2_replace(text)
                if text_changed:
                    bound.arguments[text_parameter] = prepared_text
            elif not mode:
                prepared_text, entities = _custom_emoji_entities(text)
                if entities:
                    bound.arguments[text_parameter] = prepared_text
                    bound.arguments[entities_parameter] = existing_entities + entities
                    text_changed = True
                else:
                    text_changed = False
            else:
                text_changed = False
            changed = changed or text_changed

        reply_markup = bound.arguments.get('reply_markup')
        if reply_markup is not None:
            prepared_markup, markup_changed = _prepare_custom_keyboard(reply_markup)
            if markup_changed:
                bound.arguments['reply_markup'] = prepared_markup
                changed = True

        if not changed:
            return await method(*args, **kwargs)
        try:
            return await method(*bound.args, **bound.kwargs)
        except BadRequest as error:
            if not _is_custom_emoji_api_error(error):
                raise
            # Preserve the original UI and ensure bots without the required eligibility still work.
            fallback = inspect.BoundArguments(signature, original_arguments)
            fallback_text = fallback.arguments.get(text_parameter)
            if isinstance(fallback_text, str) and not fallback.arguments.get(entities_parameter):
                fallback.arguments[text_parameter] = _replace_fallback_symbols(fallback_text)
            fallback_markup = fallback.arguments.get('reply_markup')
            if fallback_markup is not None:
                plain_markup, fallback_markup_changed = _prepare_custom_keyboard(
                    fallback_markup, use_icons=False)
                if fallback_markup_changed:
                    fallback.arguments['reply_markup'] = plain_markup
            return await method(*fallback.args, **fallback.kwargs)

    async def send_message(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().send_message, args, kwargs, 'text', 'entities')

    async def edit_message_text(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().edit_message_text, args, kwargs, 'text', 'entities')

    async def send_photo(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().send_photo, args, kwargs, 'caption', 'caption_entities')

    async def edit_message_caption(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().edit_message_caption, args, kwargs, 'caption', 'caption_entities')

    async def send_document(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().send_document, args, kwargs, 'caption', 'caption_entities')

    async def send_video(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().send_video, args, kwargs, 'caption', 'caption_entities')

    async def send_animation(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().send_animation, args, kwargs, 'caption', 'caption_entities')

    async def send_audio(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().send_audio, args, kwargs, 'caption', 'caption_entities')

    async def send_voice(self, *args, **kwargs):
        return await self._call_with_custom_emojis(
            super().send_voice, args, kwargs, 'caption', 'caption_entities')


# ============================================================
# CONFIG
# ============================================================
BOT_TOKEN = os.getenv("BOT_TOKEN", "8929397197:AAGQDcuFpm2d4-x7-qO9Cjuk907-pU-DE9M").strip()
ADMIN_IDS = [int(value) for value in os.getenv("ADMIN_IDS", "7998643430").split(",") if value.strip()]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("FirebaseSMSBot")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

# ============================================================
# CONSTANTS
# ============================================================
FB_REQUEST_TIMEOUT = 6
FB_RETRY_MAX = 1
FB_RETRY_BACKOFF = 1.2
FB_CLIENTS_MAX_BYTES = 50 * 1024 * 1024
FB_MESSAGES_LIMIT = 5
MAX_FIREBASES = 40
CLEANUP_INTERVAL = 60
ADMIN_PANEL_EDIT_INTERVAL = 5
# A number is considered active only when its newest valid OTP is this recent.
# Keep this as the single source of truth for cache refresh, scanning, and UI.
RECENT_OTP_HOURS = 4
# CHECK OTP accepts an OTP received up to 10 seconds before the tap and keeps
# CHECK OTP accepts an OTP received up to 60 seconds before the tap and keeps
# checking for 30 seconds after the tap for an OTP that arrives during the tap.
OTP_CHECK_LOOKBACK_SECONDS = 30
OTP_CHECK_WAIT_SECONDS = 10

# Referral
REFERRAL_HOURS = 1

# Gift
GIFT_ACCESS_MAX_HOURS = 24 * 365  # 1 year max per gift

# Files
FORCE_JOIN_FILE = os.getenv("FORCE_JOIN_FILE", "force_join_channels.json")
USER_IDS_FILE = os.getenv("USER_IDS_FILE", "bot_users.json")
MAINTENANCE_FILE = os.getenv("MAINTENANCE_FILE", "maintenance_mode.json")
_BOT_DIR = os.path.dirname(os.path.abspath(__file__))
_config_file_env = os.getenv("GLOBAL_FB_FILE", "global_firebases.json").strip()
GLOBAL_FB_FILE = (_config_file_env if os.path.isabs(_config_file_env)
                  else os.path.join(_BOT_DIR, _config_file_env))
GLOBAL_DEVICE_CACHE_FILE = os.getenv("GLOBAL_DEVICE_CACHE_FILE", "global_devices_cache.json")
REFERRAL_DB_FILE = os.getenv("REFERRAL_DB_FILE", "referrals.json")
PAYMENT_CONFIG_FILE = os.getenv("PAYMENT_CONFIG_FILE", "payment_config.json")

# Shared with main.py through its Realtime Database bot_data node. The auth
# value is supplied at runtime; never persist or log it in the bot source.
SHARED_DATA_BASE_URL = os.getenv(
    "SHARED_DATA_BASE_URL", "https://bot-6b860-default-rtdb.firebaseio.com"
).strip().rstrip("/")
SHARED_DATA_AUTH = os.getenv("SHARED_DATA_AUTH", "").strip()
SHARED_DATA_NODE = "bot_data"
# Shared data is an enhancement for access/profile synchronization; it must
# never make Telegram's /start wait for a long dead-network timeout.
SHARED_DATA_TIMEOUT = 8
SHARED_DATA_REFRESH_INTERVAL = 60

ACCESS_CHECK_INTERVAL = 45
CHANNEL_MEMBERSHIP_CHECK_INTERVAL = 120
CHANNEL_MEMBERSHIP_CONCURRENCY = 20
ADMIN_DEVICE_REFRESH_INTERVAL = 180
ACCESS_EXPIRY_WARNING_SECONDS = 3 * 60
DEVICE_STATUS_CHECK_INTERVAL = 5
_GLOBAL_REFRESH_TASK = None
# Short-lived caches reduce repeated external API calls while keeping access fresh.
MEMBERSHIP_CACHE_TTL = 300.0
# Use stale-while-refresh behaviour for normal button clicks.  The shared
# record is still refreshed regularly, but a slow Firebase request should not
# block every Telegram callback.
SHARED_USER_CACHE_TTL = 60.0
RECENT_OTP_CACHE_TTL = 60.0

# SMS monitoring load control (50+ users safe):
# - Ek device par ek hi shared poller chalta hai; us device ko dekhne wale
#   saare users usi poller se OTP alert paate hain (duplicate Firebase
#   requests nahi hoti).
# - Har poller apna HTTP session reuse karta hai (per-poll session nahi).
# - Ek time par max SMS_MONITOR_MAX_CONCURRENT Firebase fetches hi chalenge.
SMS_MONITOR_POLL_INTERVAL = 3.0
SMS_MONITOR_MAX_CONCURRENT = 30

DEFAULT_CHANNELS = [
    {"id": "@eraXbackUP", "label": "eraXbackUP", "url": "https://t.me/eraXbackUP"},
    {"id": "@EraXotpUpdates", "label": "EraXotpUpdates", "url": "https://t.me/EraXotpUpdates"},
    {"id": "@EraXEarners", "label": "EraXEarners", "url": "https://t.me/EraXEarners"},
    {"id": "@eraXearner", "label": "eraXearner", "url": "https://t.me/eraXearner"},
]


# ============================================================
# FILE HELPERS
# ============================================================
def _parse_channel_items(raw: str):
    channels = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        parts = [part.strip() for part in item.split("|", 2)]
        identifier = parts[0]
        label = parts[1] if len(parts) > 1 and parts[1] else identifier
        join_url = parts[2] if len(parts) > 2 and parts[2] else (
            f"https://t.me/{identifier.lstrip('@')}"
            if identifier.startswith("@") else "")
        channels.append({"id": identifier, "label": label, "url": join_url})
    return channels


def _load_required_channels():
    try:
        with open(FORCE_JOIN_FILE, "r", encoding="utf-8") as fh:
            saved = json.load(fh)
        if isinstance(saved, list):
            return [item for item in saved
                    if isinstance(item, dict) and item.get("id")]
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return list(DEFAULT_CHANNELS)


def _save_required_channels():
    try:
        with open(FORCE_JOIN_FILE, "w", encoding="utf-8") as fh:
            json.dump(REQUIRED_CHANNELS, fh, ensure_ascii=False, indent=2)
    except OSError as exc:
        logger.warning("could not save force-join channels: %s", exc)


def _load_user_ids():
    try:
        with open(USER_IDS_FILE, "r", encoding="utf-8") as fh:
            values = json.load(fh)
        return {int(value) for value in values}
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError, ValueError):
        return set()


def _save_user_ids():
    try:
        with open(USER_IDS_FILE, "w", encoding="utf-8") as fh:
            json.dump(sorted(known_users), fh)
    except OSError as exc:
        logger.warning("could not save user ids: %s", exc)


def _load_maintenance_mode() -> bool:
    try:
        with open(MAINTENANCE_FILE, "r", encoding="utf-8") as fh:
            saved = json.load(fh)
        return bool(saved.get("enabled", False)) if isinstance(saved, dict) else bool(saved)
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError):
        return False


def _save_maintenance_mode():
    try:
        with open(MAINTENANCE_FILE, "w", encoding="utf-8") as fh:
            json.dump({"enabled": maintenance_mode}, fh)
    except OSError as exc:
        logger.warning("could not save maintenance mode: %s", exc)


def _load_global_firebases():
    try:
        with open(GLOBAL_FB_FILE, "r", encoding="utf-8") as fh:
            saved = json.load(fh)
        if not isinstance(saved, list):
            return []
        out = []
        for i, item in enumerate(saved):
            if isinstance(item, dict) and item.get("url"):
                raw = str(item["url"]).strip()
                parts = urlsplit(raw)
                u = urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))
                while u.endswith(".json"):
                    u = u[:-5].rstrip("/")
                if "firebaseio.com" in u or "firebasedatabase.app" in u:
                    tag = str(item.get("tag") or f"FB{i + 1}")
                    global_fb_labels[u] = str(item.get("label") or tag)
                    key = str(item.get("key") or "").strip()
                    if key:
                        global_fb_keys[u] = key
                    out.append((u, tag))
        logger.info("Loaded %d Firebase entries from %s", len(out), GLOBAL_FB_FILE)
        return out
    except FileNotFoundError:
        logger.warning("Firebase config file not found: %s", GLOBAL_FB_FILE)
        return []
    except (json.JSONDecodeError, OSError, TypeError, ValueError) as exc:
        logger.warning("Could not load Firebase config %s: %s", GLOBAL_FB_FILE, exc)
        return []


def _save_global_firebases(*, schedule_shared: bool = True) -> bool:
    try:
        # Keep source database keys in the shared RTDB only, not the local cache.
        payload = [{"url": url, "tag": tag} for url, tag in global_fb_list]
        parent = os.path.dirname(GLOBAL_FB_FILE)
        if parent:
            os.makedirs(parent, exist_ok=True)
        temp_file = GLOBAL_FB_FILE + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        os.replace(temp_file, GLOBAL_FB_FILE)
        logger.info("Saved %d Firebase entries to %s", len(payload), GLOBAL_FB_FILE)
        if schedule_shared and _SHARED_DATA_READY:
            _schedule_shared_config_sync()
        return True
    except OSError as exc:
        logger.warning("could not save global firebases to %s: %s", GLOBAL_FB_FILE, exc)
        try:
            if os.path.exists(GLOBAL_FB_FILE + ".tmp"):
                os.remove(GLOBAL_FB_FILE + ".tmp")
        except OSError:
            pass
        return False


def _retag_global_firebases():
    global global_fb_list
    global_fb_list = [(url, f"FB{i + 1}") for i, (url, _) in enumerate(global_fb_list)]


# ============================================================
# GLOBAL STATE
# ============================================================
# Load the persisted list, falling back to the four owner-provided channels.
REQUIRED_CHANNELS = _load_required_channels()
maintenance_mode = _load_maintenance_mode()
global_fb_keys: Dict[str, str] = {}
global_fb_labels: Dict[str, str] = {}
SHARED_USER_IDS: Set[int] = set()
SHARED_USER_CACHE: Dict[str, dict] = {}
_SHARED_HTTP_SESSION: Optional[aiohttp.ClientSession] = None
_SHARED_USER_REFRESHED_AT: Dict[str, float] = {}
_MEMBERSHIP_CACHE: Dict[int, Tuple[float, List[dict]]] = {}
SHARED_REFERRAL_HOURS: Optional[float] = None
_SHARED_DATA_READY = False
_SHARED_SOURCE_URLS: Set[str] = set()
# URLs deleted by an admin stay suppressed while a stale shared-config write
# is retrying; otherwise the refresh loop can immediately re-add them.
_DELETED_FIREBASE_URLS: Set[str] = set()
_SHARED_DIRTY_USER_IDS: Set[str] = set()
_SHARED_USER_SYNC_TASK = None
_SHARED_CONFIG_SYNC_TASK = None
global_fb_list = _load_global_firebases()
_last_refresh_time: float = time.monotonic()

known_users = _load_user_ids()
user_access_state: Dict[int, bool] = {}

# ---- Shared main.py Realtime Database helpers ----
_SHARED_IST = timezone(timedelta(hours=5, minutes=30))
_SHARED_REQUEST_FAILED = object()
SHARED_USER_NOT_FOUND: Set[str] = set()
# Kept for channel-membership invalidation.  Older revisions referenced this
# set without defining it, causing a NameError whenever a member left a
# required channel.
verified_access_users: Set[int] = set()


async def _shared_request(method: str, path: str = "", *, payload=None,
                          shallow: bool = False, silent: bool = False):
    endpoint = f"{SHARED_DATA_BASE_URL}/{SHARED_DATA_NODE}"
    if path:
        endpoint += "/" + path.strip("/")
    endpoint += ".json"
    params = {"auth": SHARED_DATA_AUTH} if SHARED_DATA_AUTH else {}
    if shallow:
        params["shallow"] = "true"
    if silent and method.upper() != "GET":
        params["print"] = "silent"
    owned_session = _SHARED_HTTP_SESSION is None or _SHARED_HTTP_SESSION.closed
    session = (aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=SHARED_DATA_TIMEOUT))
               if owned_session else _SHARED_HTTP_SESSION)
    try:
        async with session.request(method.upper(), endpoint, params=params,
                                   json=payload) as response:
            if not 200 <= response.status < 300:
                logger.warning("shared Firebase request failed: method=%s status=%s",
                               method.upper(), response.status)
                return _SHARED_REQUEST_FAILED
            if method.upper() != "GET":
                return True
            return await response.json(content_type=None)
    except Exception as exc:
        logger.warning("shared Firebase request failed: method=%s error=%s",
                       method.upper(), type(exc).__name__)
        return _SHARED_REQUEST_FAILED
    finally:
        if owned_session:
            await session.close()


def _shared_expiry_to_epoch(value) -> float:
    if value is None or value == "":
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M:%S"):
        try:
            parsed = datetime.strptime(text, fmt).replace(tzinfo=_SHARED_IST)
            return parsed.timestamp()
        except ValueError:
            pass
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=_SHARED_IST)
        return parsed.timestamp()
    except (TypeError, ValueError, OverflowError):
        return 0.0


def _shared_epoch_to_expiry(value):
    try:
        epoch = float(value or 0)
        if epoch <= 0:
            return None
        return datetime.fromtimestamp(epoch, _SHARED_IST).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError, OverflowError, OSError):
        return None


def _apply_shared_user_record(user_id: int, record: dict):
    uid = str(user_id)
    if not isinstance(record, dict):
        return
    SHARED_USER_CACHE[uid] = dict(record)
    _SHARED_USER_REFRESHED_AT[uid] = time.monotonic()
    SHARED_USER_IDS.add(int(user_id))
    known_users.add(int(user_id))
    local = REFERRAL_DB.get(uid)
    if isinstance(local, dict):
        local["access_expires_at"] = _shared_expiry_to_epoch(record.get("expires_at"))
        local["referred_by"] = record.get("referred_by")
        try:
            local["referral_count"] = int(record.get("referral_count", 0) or 0)
        except (TypeError, ValueError):
            local["referral_count"] = 0
        local["banned"] = bool(record.get("banned", False))


async def _refresh_shared_user_record(user_id: int) -> bool:
    uid = str(int(user_id))
    now = time.monotonic()
    if uid in _SHARED_DIRTY_USER_IDS:
        return True
    refreshed_at = _SHARED_USER_REFRESHED_AT.get(uid, 0.0)
    if now - refreshed_at < SHARED_USER_CACHE_TTL:
        return uid in SHARED_USER_CACHE
    record = await _shared_request("GET", f"users/{uid}")
    if isinstance(record, dict):
        if uid in _SHARED_DIRTY_USER_IDS:
            SHARED_USER_NOT_FOUND.discard(uid)
            return True
        _apply_shared_user_record(int(user_id), record)
        SHARED_USER_NOT_FOUND.discard(uid)
        return True
    if record is _SHARED_REQUEST_FAILED:
        return False
    if record is None:
        SHARED_USER_CACHE.pop(uid, None)
        _SHARED_USER_REFRESHED_AT[uid] = time.monotonic()
        SHARED_USER_NOT_FOUND.add(uid)
        return False
    return False


_SHARED_USER_REFRESH_TASKS: Dict[str, asyncio.Task] = {}


def _refresh_shared_user_nonblocking(user_id: int):
    """Refresh a cached user without blocking a Telegram callback."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    uid = str(int(user_id))
    running = _SHARED_USER_REFRESH_TASKS.get(uid)
    if running is not None and not running.done():
        return

    async def _refresh():
        try:
            await _refresh_shared_user_record(int(user_id))
        except Exception as exc:
            logger.debug("background shared-user refresh failed uid=%s: %s", uid, exc)

    task = loop.create_task(_refresh())
    _SHARED_USER_REFRESH_TASKS[uid] = task

    def _clear(done_task):
        if _SHARED_USER_REFRESH_TASKS.get(uid) is done_task:
            _SHARED_USER_REFRESH_TASKS.pop(uid, None)

    task.add_done_callback(_clear)


async def _persist_shared_user_profile(user_id: int, username: str, name: str):
    uid = int(user_id)
    key = str(uid)
    if key not in SHARED_USER_CACHE and key not in SHARED_USER_NOT_FOUND:
        # A failed read is not proof that the user is absent; avoid overwriting
        # existing access data during a transient Firebase outage.
        return
    existing = SHARED_USER_CACHE.get(key, {})
    rec = _ensure_user_record(uid)
    payload = {
        "username": username or "",
        "name": name or "",
        "joined": existing.get("joined") or datetime.now(_SHARED_IST).strftime("%Y-%m-%d %H:%M:%S"),
        "expires_at": _shared_epoch_to_expiry(rec.get("access_expires_at", 0)),
        "referred_by": rec.get("referred_by"),
        "referral_count": int(rec.get("referral_count", 0) or 0),
        "banned": bool(rec.get("banned", False)),
    }
    result = await _shared_request("PATCH", f"users/{key}", payload=payload, silent=True)
    if result is True:
        SHARED_USER_CACHE.setdefault(key, {}).update(payload)
        SHARED_USER_IDS.add(uid)
        known_users.add(uid)


def _schedule_shared_user_sync():
    global _SHARED_USER_SYNC_TASK
    if not _SHARED_DIRTY_USER_IDS:
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    if _SHARED_USER_SYNC_TASK is None or _SHARED_USER_SYNC_TASK.done():
        _SHARED_USER_SYNC_TASK = loop.create_task(_flush_shared_user_updates())


async def _flush_shared_user_updates():
    while _SHARED_DIRTY_USER_IDS:
        batch = sorted(_SHARED_DIRTY_USER_IDS)[:250]
        payload = {}
        for uid in batch:
            rec = REFERRAL_DB.get(uid)
            if not isinstance(rec, dict):
                continue
            payload[uid] = {
                "expires_at": _shared_epoch_to_expiry(rec.get("access_expires_at", 0)),
                "referred_by": rec.get("referred_by"),
                "referral_count": int(rec.get("referral_count", 0) or 0),
                "banned": bool(rec.get("banned", False)),
            }
        if not payload:
            _SHARED_DIRTY_USER_IDS.difference_update(batch)
            continue
        result = await _shared_request("PATCH", "users", payload=payload, silent=True)
        if result is not True:
            return
        for uid in batch:
            _SHARED_DIRTY_USER_IDS.discard(uid)
            if uid in payload:
                SHARED_USER_CACHE.setdefault(uid, {}).update(payload[uid])
                SHARED_USER_IDS.add(int(uid))
                known_users.add(int(uid))


def _mark_shared_users_dirty(*user_ids):
    for user_id in user_ids:
        try:
            uid = str(int(user_id))
        except (TypeError, ValueError):
            continue
        rec = REFERRAL_DB.get(uid)
        if isinstance(rec, dict):
            try:
                referral_count = int(rec.get("referral_count", 0) or 0)
            except (TypeError, ValueError):
                referral_count = 0
            SHARED_USER_CACHE.setdefault(uid, {}).update({
                "expires_at": _shared_epoch_to_expiry(rec.get("access_expires_at", 0)),
                "referred_by": rec.get("referred_by"),
                "referral_count": referral_count,
                "banned": bool(rec.get("banned", False)),
            })
        _SHARED_DIRTY_USER_IDS.add(uid)
    _schedule_shared_user_sync()


async def _persist_shared_referral_hours(hours: float):
    global SHARED_REFERRAL_HOURS
    result = await _shared_request("PATCH", payload={"referral_hours": float(hours)}, silent=True)
    if result is True:
        SHARED_REFERRAL_HOURS = float(hours)


async def _persist_shared_firebase_configs():
    configs = []
    for url, tag in global_fb_list:
        configs.append({
            "url": url,
            "label": global_fb_labels.get(url) or tag,
            "key": global_fb_keys.get(url, ""),
        })
    return await _shared_request("PATCH", payload={"firebase_configs": configs}, silent=True)


def _schedule_shared_config_sync():
    global _SHARED_CONFIG_SYNC_TASK
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    if _SHARED_CONFIG_SYNC_TASK is None or _SHARED_CONFIG_SYNC_TASK.done():
        _SHARED_CONFIG_SYNC_TASK = loop.create_task(_persist_shared_firebase_configs())


async def _sync_shared_store_on_startup():
    global SHARED_REFERRAL_HOURS, _SHARED_DATA_READY, global_fb_list
    global _SHARED_SOURCE_URLS
    ids_task = _shared_request("GET", "users", shallow=True)
    configs_task = _shared_request("GET", "firebase_configs")
    hours_task = _shared_request("GET", "referral_hours")
    ids_data, configs_data, hours_data = await asyncio.gather(
        ids_task, configs_task, hours_task, return_exceptions=True)
    if isinstance(ids_data, dict):
        for raw_uid in ids_data:
            try:
                SHARED_USER_IDS.add(int(raw_uid))
            except (TypeError, ValueError):
                continue
        before = len(known_users)
        known_users.update(SHARED_USER_IDS)
        if len(known_users) != before:
            _save_user_ids()
    if isinstance(hours_data, (int, float)) and float(hours_data) > 0:
        SHARED_REFERRAL_HOURS = float(hours_data)
        REFERRAL_DB.setdefault(_REFERRAL_SETTINGS_KEY, {})["reward_hours"] = SHARED_REFERRAL_HOURS
    if not isinstance(configs_data, list):
        _SHARED_DATA_READY = isinstance(ids_data, dict) or isinstance(hours_data, (int, float))
        logger.warning("shared Firebase source list unavailable; preserving existing source list")
        return _SHARED_DATA_READY
    merged = []
    seen = set()
    for item in configs_data:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        parts = urlsplit(str(item["url"]).strip())
        url = urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))
        while url.endswith(".json"):
            url = url[:-5].rstrip("/")
        if not ("firebaseio.com" in url or "firebasedatabase.app" in url) or url in seen:
            continue
        if len(merged) >= MAX_FIREBASES:
            break
        seen.add(url)
        global_fb_labels[url] = str(item.get("label") or item.get("tag") or f"FB{len(merged)+1}")
        key = str(item.get("key") or "").strip()
        if key:
            global_fb_keys[url] = key
        else:
            global_fb_keys.pop(url, None)
        merged.append((url, f"FB{len(merged)+1}"))
    _SHARED_SOURCE_URLS = set(seen)
    # A valid shared list is authoritative.  Do not merge local-only entries
    # back in, otherwise a Firebase deleted by the admin can reappear at
    # startup synchronization.
    if merged:
        global_fb_list = merged
        _retag_global_firebases()
        _SHARED_DATA_READY = True
        _save_global_firebases()
        _schedule_shared_config_sync()
    else:
        _SHARED_DATA_READY = isinstance(ids_data, dict) or isinstance(configs_data, list)
    logger.info("shared Firebase loaded: users=%d firebase_configs=%d",
                len(SHARED_USER_IDS), len(global_fb_list))
    return _SHARED_DATA_READY


async def _refresh_shared_firebase_configs():
    global global_fb_list, _SHARED_SOURCE_URLS
    configs = await _shared_request("GET", "firebase_configs")
    if not isinstance(configs, list):
        return
    remote = []
    remote_urls = set()
    for item in configs:
        if not isinstance(item, dict) or not item.get("url"):
            continue
        parts = urlsplit(str(item["url"]).strip())
        url = urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))
        while url.endswith(".json"):
            url = url[:-5].rstrip("/")
        if (not ("firebaseio.com" in url or "firebasedatabase.app" in url)
                or url in remote_urls or url in _DELETED_FIREBASE_URLS):
            continue
        if len(remote) >= MAX_FIREBASES:
            break
        remote_urls.add(url)
        global_fb_labels[url] = str(item.get("label") or item.get("tag") or f"FB{len(remote)+1}")
        key = str(item.get("key") or "").strip()
        if key:
            global_fb_keys[url] = key
        else:
            global_fb_keys.pop(url, None)
        remote.append((url, f"FB{len(remote)+1}"))
    local_only = [
        (url, tag) for url, tag in global_fb_list
        if url not in _SHARED_SOURCE_URLS and url not in remote_urls
    ]
    merged = remote + local_only[:max(0, MAX_FIREBASES - len(remote))]
    changed = merged != global_fb_list
    for removed_url in _SHARED_SOURCE_URLS - remote_urls:
        global_fb_keys.pop(removed_url, None)
        global_fb_labels.pop(removed_url, None)
    _SHARED_SOURCE_URLS = remote_urls
    if changed:
        global_fb_list = merged
        _retag_global_firebases()
        _save_global_firebases()
        _schedule_shared_config_sync()
        logger.info("shared Firebase source list refreshed: %d databases", len(merged))


async def _shared_config_refresh_loop():
    while True:
        try:
            await asyncio.sleep(SHARED_DATA_REFRESH_INTERVAL)
            await _refresh_shared_firebase_configs()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("shared Firebase config refresh failed: %s", type(exc).__name__)


# ---- Referral DB ----
_referral_lock = asyncio.Lock()


def _load_referral_db() -> Dict[str, dict]:
    try:
        with open(REFERRAL_DB_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            return data
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError):
        pass
    return {}


def _save_referral_db():
    try:
        with open(REFERRAL_DB_FILE, "w", encoding="utf-8") as fh:
            json.dump(REFERRAL_DB, fh, ensure_ascii=False, indent=2)
    except OSError as exc:
        logger.warning("could not save referral db: %s", exc)


REFERRAL_DB: Dict[str, dict] = _load_referral_db()
_REFERRAL_SETTINGS_KEY = "__settings__"


def get_referral_hours() -> float:
    """Return the main.py-shared referral reward when available."""
    try:
        value = (SHARED_REFERRAL_HOURS if SHARED_REFERRAL_HOURS is not None else
                 REFERRAL_DB.get(_REFERRAL_SETTINGS_KEY, {}).get(
                     "reward_hours", REFERRAL_HOURS))
        value = float(value)
        return value if value > 0 else float(REFERRAL_HOURS)
    except (TypeError, ValueError):
        return float(REFERRAL_HOURS)


def set_referral_hours(hours: float):
    if hours <= 0:
        raise ValueError("referral reward must be positive")
    global SHARED_REFERRAL_HOURS
    SHARED_REFERRAL_HOURS = float(hours)
    REFERRAL_DB.setdefault(_REFERRAL_SETTINGS_KEY, {})["reward_hours"] = float(hours)
    _save_referral_db()
    try:
        asyncio.get_running_loop().create_task(_persist_shared_referral_hours(float(hours)))
    except RuntimeError:
        pass


def format_referral_reward(hours=None) -> str:
    """Format the configured reward for user-facing messages."""
    total_minutes = max(1, round((get_referral_hours() if hours is None else float(hours)) * 60))
    if total_minutes % 60 == 0:
        value = total_minutes // 60
        return f"{value} hour" if value == 1 else f"{value} hours"
    return f"{total_minutes} minute" if total_minutes == 1 else f"{total_minutes} minutes"


def _default_payment_config() -> dict:
    return {
        "upi_id": "",
        "upi_qr_file_id": "",
        "upi_accounts": [],
        "upi_enabled": False,
        "usdt_enabled": False,
        "usdt_wallet": "",
        "usdt_network": "TRC20",
        "usdt_qr_file_id": "",
        "usdt_networks": {
            "bep20": {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []},
            "trc20": {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []},
        },
        "inr_plans": [],
        "usdt_plans": [],
        "pending_payments": {},
    }


def _load_payment_config() -> dict:
    defaults = _default_payment_config()
    try:
        with open(PAYMENT_CONFIG_FILE, "r", encoding="utf-8") as fh:
            saved = json.load(fh)
        if not isinstance(saved, dict):
            return defaults
        had_upi_enabled_setting = "upi_enabled" in saved
        for key, value in defaults.items():
            saved.setdefault(key, value)
        # Migrate the earlier combined-plan format into separate INR/USDT lists.
        if "plans" in saved:
            old_plans = saved.pop("plans") if isinstance(saved.get("plans"), list) else []
            if not saved.get("inr_plans"):
                saved["inr_plans"] = [
                    {"id": str(p.get("id", "inr")), "hours": p.get("hours", 0),
                     "price": p.get("price_inr", 0)} for p in old_plans]
            if not saved.get("usdt_plans"):
                saved["usdt_plans"] = [
                    {"id": "usd" + str(i + 1), "hours": p.get("hours", 0),
                     "price": p.get("price_usdt", 0)}
                    for i, p in enumerate(old_plans)]
        for key in ("inr_plans", "usdt_plans"):
            if not isinstance(saved.get(key), list):
                saved[key] = defaults[key]
        if not isinstance(saved.get("upi_accounts"), list):
            saved["upi_accounts"] = []
        # Convert the old single UPI record into the new account list once.
        if not saved["upi_accounts"] and (saved.get("upi_id") or saved.get("upi_qr_file_id")):
            saved["upi_accounts"] = [{
                "id": "upi_default",
                "upi_id": saved.get("upi_id", ""),
                "qr_file_id": saved.get("upi_qr_file_id", ""),
                "is_default": True,
            }]
        if saved.get("upi_accounts"):
            default_found = any(a.get("is_default") for a in saved["upi_accounts"])
            if not default_found:
                saved["upi_accounts"][0]["is_default"] = True
        if not had_upi_enabled_setting:
            saved["upi_enabled"] = bool(saved.get("upi_id") or saved["upi_accounts"])
        if not isinstance(saved.get("pending_payments"), dict):
            saved["pending_payments"] = {}
        if not isinstance(saved.get("usdt_networks"), dict):
            saved["usdt_networks"] = defaults["usdt_networks"]
        for net in ("bep20", "trc20"):
            saved["usdt_networks"].setdefault(net, defaults["usdt_networks"][net].copy())
            cfg = saved["usdt_networks"][net]
            cfg.setdefault("plans", [])
        # Preserve the previous single-USDT configuration under its selected network.
        if saved.get("usdt_wallet"):
            net = "bep20" if str(saved.get("usdt_network", "TRC20")).upper().startswith("BEP") else "trc20"
            cfg = saved["usdt_networks"][net]
            if not cfg.get("wallet"):
                cfg["wallet"] = saved.get("usdt_wallet", "")
            if not cfg.get("qr_file_id"):
                cfg["qr_file_id"] = saved.get("usdt_qr_file_id", "")
            cfg["enabled"] = bool(cfg.get("wallet"))
            if not cfg.get("plans"):
                cfg["plans"] = list(saved.get("usdt_plans", []))
        return saved
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError):
        return defaults


def _save_payment_config(*, sync_remote: bool = True):
    temp_path = PAYMENT_CONFIG_FILE + ".tmp"
    try:
        with open(temp_path, "w", encoding="utf-8") as fh:
            json.dump(PAYMENT_CONFIG, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(temp_path, PAYMENT_CONFIG_FILE)
    except OSError as exc:
        logger.warning("could not save payment config: %s", exc)
        try:
            if os.path.exists(temp_path):
                os.remove(temp_path)
        except OSError:
            pass
    if sync_remote:
        _schedule_shared_payment_sync()


PAYMENT_CONFIG = _load_payment_config()


def _default_upi_account() -> dict:
    accounts = PAYMENT_CONFIG.get("upi_accounts", [])
    for account in accounts:
        if account.get("is_default"):
            return account
    return accounts[0] if accounts else {"id": "", "upi_id": "", "qr_file_id": ""}


def _sync_default_upi_legacy_fields():
    account = _default_upi_account()
    PAYMENT_CONFIG["upi_id"] = account.get("upi_id", "")
    PAYMENT_CONFIG["upi_qr_file_id"] = account.get("qr_file_id", "")


def _normalize_remote_payment_plans(raw, prefix: str):
    if isinstance(raw, dict):
        raw = list(raw.values())
    if not isinstance(raw, list):
        return None
    plans = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            continue
        try:
            hours = float(item.get("hours", 0))
            price = float(item.get("price", item.get("price_inr", item.get("price_usdt", 0))))
        except (TypeError, ValueError):
            continue
        if hours <= 0 or price < 0:
            continue
        plan = {
            "id": str(item.get("id") or f"{prefix}{index}"),
            "hours": int(hours) if hours.is_integer() else hours,
            "price": int(price) if price.is_integer() else price,
        }
        if "enabled" in item:
            plan["enabled"] = bool(item["enabled"])
        if item.get("label"):
            plan["label"] = str(item["label"])
        plans.append(plan)
    return plans


async def _sync_shared_payment_config():
    """Load payment settings and plans from the shared Firebase bot_data node."""
    names = (
        "pricing_plans", "crypto_plans", "crypto_payment_enabled",
        "upi_id", "qr_file_id", "crypto_networks", "upi_payment_enabled",
    )
    values = await asyncio.gather(
        *(_shared_request("GET", name) for name in names),
        return_exceptions=True,
    )
    remote = dict(zip(names, values))
    found = False

    pricing = remote["pricing_plans"]
    if isinstance(pricing, list):
        plans = _normalize_remote_payment_plans(pricing, "inr")
        if plans is not None:
            PAYMENT_CONFIG["inr_plans"] = plans
            found = True

    crypto_plans = remote["crypto_plans"]
    if isinstance(crypto_plans, dict):
        networks = PAYMENT_CONFIG.setdefault("usdt_networks", {})
        for net in ("bep20", "trc20"):
            if net in crypto_plans:
                plans = _normalize_remote_payment_plans(crypto_plans[net], "usd")
                if plans is not None:
                    networks.setdefault(net, {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []})["plans"] = plans
                    found = True

    saved_networks = remote["crypto_networks"]
    if isinstance(saved_networks, dict):
        networks = PAYMENT_CONFIG.setdefault("usdt_networks", {})
        for net in ("bep20", "trc20"):
            source = saved_networks.get(net)
            if not isinstance(source, dict):
                continue
            cfg = networks.setdefault(net, {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []})
            cfg["wallet"] = str(source.get("wallet") or "")
            cfg["qr_file_id"] = str(source.get("qr_file_id") or "")
            cfg["enabled"] = bool(source.get("enabled", bool(cfg["wallet"])))
            found = True

    if isinstance(remote["crypto_payment_enabled"], bool):
        PAYMENT_CONFIG["usdt_enabled"] = remote["crypto_payment_enabled"]
        found = True

    upi_id = remote["upi_id"]
    upi_qr = remote["qr_file_id"]
    if isinstance(upi_id, str) or isinstance(upi_qr, str):
        current = _default_upi_account()
        upi_id = upi_id if isinstance(upi_id, str) else current.get("upi_id", "")
        upi_qr = upi_qr if isinstance(upi_qr, str) else current.get("qr_file_id", "")
        if upi_id or upi_qr:
            PAYMENT_CONFIG["upi_accounts"] = [{
                "id": "upi_default", "upi_id": upi_id,
                "qr_file_id": upi_qr, "is_default": True,
            }]
        else:
            PAYMENT_CONFIG["upi_accounts"] = []
        _sync_default_upi_legacy_fields()
        found = True

    if isinstance(remote["upi_payment_enabled"], bool):
        PAYMENT_CONFIG["upi_enabled"] = remote["upi_payment_enabled"]
        found = True
    elif isinstance(upi_id, str):
        PAYMENT_CONFIG["upi_enabled"] = bool(upi_id)
        found = True

    if not found:
        logger.warning("shared payment settings unavailable; keeping local payment config")
        return False

    PAYMENT_CONFIG["usdt_plans"] = list(
        PAYMENT_CONFIG.get("usdt_networks", {}).get("trc20", {}).get("plans", [])
    )
    _save_payment_config(sync_remote=False)
    logger.info("shared payment settings loaded: INR plans=%d UPI=%s USDT=%s",
                len(PAYMENT_CONFIG.get("inr_plans", [])),
                bool(PAYMENT_CONFIG.get("upi_enabled")),
                bool(PAYMENT_CONFIG.get("usdt_enabled")))
    return True


async def _persist_shared_payment_config():
    """Persist payment edits to Firebase so they survive host restarts."""
    account = _default_upi_account()
    networks = PAYMENT_CONFIG.get("usdt_networks", {})
    crypto_plans = {}
    for net in ("bep20", "trc20"):
        cfg = networks.get(net, {})
        crypto_plans[net] = [
            {
                "id": str(plan.get("id") or ""),
                "label": str(plan.get("label") or _plan_duration(plan.get("hours", 0))),
                "hours": plan.get("hours", 0),
                "price": plan.get("price", 0),
                "enabled": bool(plan.get("enabled", True)),
            }
            for plan in cfg.get("plans", [])
        ]
    payload = {
        "pricing_plans": [
            {"id": str(plan.get("id") or ""), "hours": plan.get("hours", 0), "price": plan.get("price", 0)}
            for plan in PAYMENT_CONFIG.get("inr_plans", [])
        ],
        "crypto_plans": crypto_plans,
        "crypto_payment_enabled": bool(PAYMENT_CONFIG.get("usdt_enabled", False)),
        "upi_payment_enabled": bool(PAYMENT_CONFIG.get("upi_enabled", False)),
        "upi_id": account.get("upi_id", ""),
        "qr_file_id": account.get("qr_file_id", ""),
    }
    results = await asyncio.gather(
        _shared_request("PATCH", payload=payload, silent=True),
        *(
            _shared_request(
                "PATCH", f"crypto_networks/{net}",
                payload={
                    "enabled": bool(networks.get(net, {}).get("enabled", False)),
                    "wallet": networks.get(net, {}).get("wallet", ""),
                    "qr_file_id": networks.get(net, {}).get("qr_file_id", ""),
                }, silent=True,
            )
            for net in ("bep20", "trc20")
        ),
        return_exceptions=True,
    )
    if any(result is not True for result in results):
        logger.warning("one or more shared payment settings failed to save")


_SHARED_PAYMENT_SYNC_TASK = None
_SHARED_PAYMENT_DIRTY = False


def _schedule_shared_payment_sync():
    global _SHARED_PAYMENT_SYNC_TASK, _SHARED_PAYMENT_DIRTY
    _SHARED_PAYMENT_DIRTY = True
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    if _SHARED_PAYMENT_SYNC_TASK is None or _SHARED_PAYMENT_SYNC_TASK.done():
        _SHARED_PAYMENT_SYNC_TASK = loop.create_task(_flush_shared_payment_sync())


async def _flush_shared_payment_sync():
    global _SHARED_PAYMENT_DIRTY
    while _SHARED_PAYMENT_DIRTY:
        _SHARED_PAYMENT_DIRTY = False
        await _persist_shared_payment_config()


def _plan_duration(hours) -> str:
    hours = float(hours)
    if hours >= 24 and hours % 24 == 0:
        days = int(hours // 24)
        return f"{days} Day" if days == 1 else f"{days} Days"
    return f"{hours:g} Hours"

_PHONE_PATTERNS = [
    re.compile(r'\b(?:\+91|91|0)?([6-9]\d{9})\b'),
    re.compile(r'\b(?:phone|mobile|number)[\s:]*([6-9]\d{9})\b', re.IGNORECASE),
    re.compile(r'[^0-9]([6-9]\d{9})[^0-9]'),
    re.compile(r'(\+91[-\s]?[6-9][0-9]{9})'),
    re.compile(r'(?:\b91)([6-9][0-9]{9})\b'),
    re.compile(r'(?:^|\s|:)([6-9][0-9]{9})(?:\s|$|\.)'),
]


# ============================================================
# REFERRAL HELPERS
# ============================================================
def _ensure_user_record(user_id: int) -> dict:
    uid = str(user_id)
    shared = SHARED_USER_CACHE.get(uid, {})
    if uid not in REFERRAL_DB:
        try:
            shared_referral_count = int(shared.get("referral_count", 0) or 0)
        except (TypeError, ValueError):
            shared_referral_count = 0
        REFERRAL_DB[uid] = {
            "access_expires_at": _shared_expiry_to_epoch(shared.get("expires_at")),
            "referrals": [],
            "referred_by": shared.get("referred_by"),
            "referral_count": shared_referral_count,
            "expired_notified": False,
            "expiry_warning_sent": False,
            "cooldown_until": 0.0,
            "banned": bool(shared.get("banned", False)),
        }
    else:
        rec = REFERRAL_DB[uid]
        rec.setdefault("access_expires_at", 0.0)
        rec.setdefault("referrals", [])
        rec.setdefault("referred_by", None)
        rec.setdefault("referral_count", len(rec.get("referrals", [])))
        rec.setdefault("expired_notified", False)
        rec.setdefault("expiry_warning_sent", False)
        rec.setdefault("cooldown_until", 0.0)
        rec.setdefault("banned", False)
        if shared:
            rec["access_expires_at"] = _shared_expiry_to_epoch(shared.get("expires_at"))
            rec["referred_by"] = shared.get("referred_by")
            try:
                rec["referral_count"] = int(shared.get("referral_count", 0) or 0)
            except (TypeError, ValueError):
                rec["referral_count"] = 0
            rec["banned"] = bool(shared.get("banned", False))
    return REFERRAL_DB[uid]


def get_remaining_seconds(user_id: int) -> float:
    if user_id in ADMIN_IDS:
        return float('inf')
    rec = _ensure_user_record(user_id)
    return max(0.0, rec.get("access_expires_at", 0.0) - time.time())


def has_access(user_id: int) -> bool:
    if user_id in ADMIN_IDS:
        return True
    if _ensure_user_record(user_id).get("banned", False):
        return False
    return get_remaining_seconds(user_id) > 0


def format_remaining_time(user_id: int) -> str:
    if user_id in ADMIN_IDS:
        return "Unlimited ♾️"
    remaining = get_remaining_seconds(user_id)
    if remaining <= 0:
        return "Expired"
    total_minutes = int(remaining // 60)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    if hours > 0 and minutes > 0:
        return f"{hours}h {minutes}m"
    elif hours > 0:
        return f"{hours}h"
    return f"{minutes}m"


def grant_access(user_id: int, seconds: int, *, persist: bool = True):
    rec = _ensure_user_record(user_id)
    now = time.time()
    current = rec.get("access_expires_at", 0.0)
    if current < now:
        rec["access_expires_at"] = now + seconds
    else:
        rec["access_expires_at"] = current + seconds
    rec["expired_notified"] = False
    rec["expiry_warning_sent"] = False
    _mark_shared_users_dirty(user_id)
    if persist:
        _save_referral_db()


def adjust_access_time(user_id: int, seconds: int):
    """Add or subtract time from a user's current access expiry."""
    rec = _ensure_user_record(user_id)
    now = time.time()
    current = float(rec.get("access_expires_at", 0.0) or 0.0)
    if seconds >= 0:
        rec["access_expires_at"] = max(current, now) + seconds
    elif current <= now:
        rec["access_expires_at"] = 0.0
    else:
        new_expiry = current + seconds
        rec["access_expires_at"] = new_expiry if new_expiry > now else 0.0
    rec["expired_notified"] = False
    rec["expiry_warning_sent"] = False
    _mark_shared_users_dirty(user_id)
    _save_referral_db()


def revoke_access(user_id: int):
    rec = _ensure_user_record(user_id)
    rec["access_expires_at"] = 0.0
    rec["expired_notified"] = False
    rec["expiry_warning_sent"] = False
    _mark_shared_users_dirty(user_id)
    _save_referral_db()


async def process_referral(referrer_id: int, referred_id: int) -> dict:
    await asyncio.gather(
        _refresh_shared_user_record(referrer_id),
        _refresh_shared_user_record(referred_id),
        return_exceptions=True,
    )
    async with _referral_lock:
        if referrer_id == referred_id:
            return {"success": False, "reason": "self_referral"}
        if referrer_id in ADMIN_IDS:
            return {"success": False, "reason": "admin_referrer"}
        if (str(referrer_id) not in REFERRAL_DB
                and str(referrer_id) not in SHARED_USER_CACHE
                and referrer_id not in SHARED_USER_IDS
                and referrer_id not in known_users):
            return {"success": False, "reason": "invalid_referrer"}
        ref_rec = _ensure_user_record(referrer_id)
        new_rec = _ensure_user_record(referred_id)
        if new_rec.get("referred_by") not in (None, "", 0, "0"):
            return {"success": False, "reason": "already_referred"}
        referrals = ref_rec.get("referrals")
        if not isinstance(referrals, list):
            referrals = []
            ref_rec["referrals"] = referrals
        if referred_id in referrals or str(referred_id) in referrals:
            return {"success": False, "reason": "duplicate"}
        now = time.time()
        current_expiry = ref_rec.get("access_expires_at", 0.0)
        try:
            current_expiry = float(current_expiry or 0.0)
        except (TypeError, ValueError):
            current_expiry = _shared_expiry_to_epoch(current_expiry)
        if current_expiry != current_expiry or current_expiry in (float("inf"), float("-inf")):
            current_expiry = 0.0
        reward_seconds = int(get_referral_hours() * 3600)
        if reward_seconds <= 0:
            return {"success": False, "reason": "invalid_reward"}
        if current_expiry < now:
            ref_rec["access_expires_at"] = now + reward_seconds
        else:
            ref_rec["access_expires_at"] = current_expiry + reward_seconds
        ref_rec["expired_notified"] = False
        referrals.append(referred_id)
        try:
            ref_rec["referral_count"] = int(ref_rec.get("referral_count", 0) or 0) + 1
        except (TypeError, ValueError):
            ref_rec["referral_count"] = len(referrals)
        new_rec["referred_by"] = referrer_id
        _mark_shared_users_dirty(referrer_id, referred_id)
        _save_referral_db()
        return {
            "success": True,
            "reason": "ok",
            "referrer_remaining": format_remaining_time(referrer_id),
        }


async def check_referred_user_left(referred_id: int):
    """When a referred user leaves channel, revoke referrer's access too."""
    try:
        await _refresh_shared_user_record(referred_id)
        uid = str(referred_id)
        rec = _ensure_user_record(referred_id)
        referrer_id = rec.get("referred_by")
        if not referrer_id:
            return None
        try:
            referrer_id = int(referrer_id)
        except (TypeError, ValueError):
            return None
        await _refresh_shared_user_record(referrer_id)
        ref_rec = _ensure_user_record(referrer_id)
        ref_rec["referrals"] = [
            r for r in ref_rec.get("referrals", []) if int(r) != int(referred_id)
        ]
        ref_rec["referral_count"] = max(0, int(ref_rec.get("referral_count", 0) or 0) - 1)
        revoke_access(referrer_id)
        rec["referred_by"] = None
        _mark_shared_users_dirty(referrer_id, referred_id)
        _save_referral_db()
        logger.info(
            "[REFERRAL] User %s left channel → referrer %s access revoked",
            referred_id, referrer_id
        )
        return referrer_id
    except Exception as exc:
        logger.error("[REFERRAL] check_referred_user_left error: %s", exc)
        return None


# ============================================================
# FIREBASE HELPERS
# ============================================================
def normalize_fb_url(url: str) -> Optional[str]:
    try:
        if not url or not isinstance(url, str):
            return None
        # Admins often paste URLs wrapped in Markdown/backticks or followed
        # by punctuation.  Clean that presentation formatting first.
        cleaned = url.strip().strip("`<>()[]{}").rstrip(".,;\n\r\t")
        if " " in cleaned and not cleaned.startswith(("http://", "https://")):
            cleaned = cleaned.split()[0]
        if "://" not in cleaned:
            cleaned = "https://" + cleaned
        parts = urlsplit(cleaned)
        if parts.scheme not in ("http", "https"):
            return None
        host = parts.netloc.lower()
        if "firebaseio.com" not in host and "firebasedatabase.app" not in host:
            return None
        path = parts.path.rstrip("/")
        while path.endswith(".json"):
            path = path[:-5].rstrip("/")
        for endpoint in ("/clients", "/devices", "/messages"):
            if path.lower().endswith(endpoint):
                path = path[:-len(endpoint)].rstrip("/")
                break
        return urlunsplit((parts.scheme, parts.netloc, path, "", ""))
    except Exception:
        return None


def _load_global_device_cache():
    try:
        with open(GLOBAL_DEVICE_CACHE_FILE, "r", encoding="utf-8") as fh:
            saved = json.load(fh)
        if not isinstance(saved, dict) or not isinstance(saved.get("devices"), dict):
            return {"devices": {}, "online_count": 0, "offline_count": 0,
                    "per_fb": {}, "updated_at": "",
                    "recent_otp_hours": RECENT_OTP_HOURS,
                    "recent_otp_device_ids": []}
        if "per_fb" not in saved:
            saved["per_fb"] = {}
        # Do not reuse IDs calculated with an older eligibility window.  The
        # next refresh or number request will rebuild them using RECENT_OTP_HOURS.
        if saved.get("recent_otp_hours") != RECENT_OTP_HOURS:
            saved["recent_otp_hours"] = None
            saved["recent_otp_device_ids"] = None
        return saved
    except (FileNotFoundError, json.JSONDecodeError, OSError, TypeError):
        return {"devices": {}, "online_count": 0, "offline_count": 0,
                "per_fb": {}, "updated_at": "",
                "recent_otp_hours": RECENT_OTP_HOURS,
                "recent_otp_device_ids": []}


def _save_global_device_cache(cache):
    try:
        tmp = f"{GLOBAL_DEVICE_CACHE_FILE}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(cache, fh, ensure_ascii=False)
        os.replace(tmp, GLOBAL_DEVICE_CACHE_FILE)
    except OSError as exc:
        logger.warning("could not save device cache: %s", exc)


global_device_cache = _load_global_device_cache()


def fb_host_short(url: str) -> str:
    try:
        s = url.replace("https://", "").replace("http://", "")
        s = s.replace(".firebaseio.com", "").replace(".firebasedatabase.app", "")
        return s.split(".")[0][:30]
    except Exception:
        return url[:30]


def build_fb_endpoint(base_url: str, path: str = "", query: str = "") -> str:
    base = normalize_fb_url(base_url) or base_url.rstrip("/")
    p = (path or "").strip("/")
    q = (query or "").strip().lstrip("?")
    key = global_fb_keys.get(normalize_fb_url(base_url) or base_url, "")
    if key and not re.search(r"(?:^|&)auth=", q):
        q = f"{q}&auth={quote(key, safe='')}" if q else f"auth={quote(key, safe='')}"
    url = f"{base}/{p}/.json" if p else f"{base}/.json"
    return f"{url}?{q}" if q else url


async def fb_get_json(session, url, *, timeout=FB_REQUEST_TIMEOUT,
                      max_bytes=FB_CLIENTS_MAX_BYTES, retries=FB_RETRY_MAX):
    last_err = ""
    for attempt in range(retries + 1):
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=timeout)) as resp:
                status = resp.status
                if status == 413:
                    return None, "TOO_LARGE", "HTTP 413"
                cl = resp.headers.get("Content-Length")
                if cl and cl.isdigit() and int(cl) > max_bytes:
                    return None, "TOO_LARGE", f"CL {cl}"
                body = b""
                async for chunk in resp.content.iter_chunked(8192):
                    body += chunk
                    if len(body) > max_bytes:
                        return None, "TOO_LARGE", "too big"
                text = body.decode("utf-8", errors="ignore").strip()
                if status in (401, 403):
                    return None, "ACCESS_DENIED", f"HTTP {status}"
                if status == 404:
                    return None, "NOT_FOUND", "HTTP 404"
                if status in (408, 504):
                    last_err = f"HTTP {status}"
                    if attempt < retries:
                        await asyncio.sleep(FB_RETRY_BACKOFF ** attempt)
                        continue
                    return None, "TIMEOUT", last_err
                if status == 429 or 500 <= status < 600:
                    last_err = f"HTTP {status}"
                    if attempt < retries:
                        await asyncio.sleep(FB_RETRY_BACKOFF ** attempt)
                        continue
                    return None, "HTTP_ERROR", last_err
                if status >= 400:
                    return None, "HTTP_ERROR", f"HTTP {status}"
                if not text or text == "null":
                    return None, "EMPTY_DATA", "null/empty"
                try:
                    data = json.loads(text)
                except json.JSONDecodeError:
                    return None, "INVALID_JSON", "json decode"
                if data is None:
                    return None, "EMPTY_DATA", "null"
                return data, "SUCCESS", ""
        except asyncio.TimeoutError:
            last_err = "timeout"
            if attempt < retries:
                await asyncio.sleep(FB_RETRY_BACKOFF ** attempt)
                continue
            return None, "TIMEOUT", last_err
        except aiohttp.ClientError as e:
            last_err = f"{type(e).__name__}"
            if attempt < retries:
                await asyncio.sleep(FB_RETRY_BACKOFF ** attempt)
                continue
            return None, "CONNECTION_ERROR", last_err
        except Exception as e:
            return None, "OTHER_ERROR", str(e)[:80]
    return None, "OTHER_ERROR", last_err or "retries exhausted"


def _get_device_name(info, cid):
    if not isinstance(info, dict):
        return cid
    for key in ("modelName", "model", "deviceName", "name"):
        v = info.get(key)
        if v and str(v).strip() and str(v) != "-":
            return str(v).strip()
    return cid


def _get_mob_no(info):
    if not isinstance(info, dict):
        return ""
    raw = (info.get("mobNo") or info.get("mob_no") or info.get("mobile")
           or info.get("phoneNumber") or info.get("phone") or "")
    if not raw:
        return ""
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if len(digits) == 10 and digits[0] in "6789":
        return digits
    return ""


def _is_valid_phone(value) -> bool:
    digits = re.sub(r"\D", "", str(value or ""))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return len(digits) == 10 and digits[0] in "6789"


def _newest_messages(msgs, limit=FB_MESSAGES_LIMIT):
    if not isinstance(msgs, dict):
        return []
    try:
        keys = sorted(msgs.keys(), key=lambda x: int(x), reverse=True)
    except (TypeError, ValueError):
        keys = list(msgs.keys())[::-1]
    return [msgs[k] for k in keys[:limit] if isinstance(msgs.get(k), dict)]


def _newest_with_keys(msgs, limit=FB_MESSAGES_LIMIT):
    if isinstance(msgs, list):
        out = []
        for i, value in list(enumerate(msgs))[-limit:][::-1]:
            if isinstance(value, dict):
                out.append((str(i), value))
        return out
    if not isinstance(msgs, dict):
        return []

    def _sort_token(k):
        s = str(k)
        try:
            return (0, int(s), "")
        except (TypeError, ValueError):
            return (1, 0, s)

    keys = sorted(msgs.keys(), key=_sort_token, reverse=True)
    out = []
    for k in keys[:limit]:
        v = msgs.get(k)
        if isinstance(v, dict):
            out.append((str(k), v))
    return out


def _extract_msg_body(m: dict) -> str:
    if not isinstance(m, dict):
        return ""
    for key in ("body", "message", "msg", "text", "content",
                "sms", "smsBody", "messageBody", "SMS", "msgBody"):
        v = m.get(key)
        if v is not None and str(v).strip():
            return str(v).strip()
    return ""


def _extract_msg_sender(m: dict) -> str:
    if not isinstance(m, dict):
        return "Unknown"
    for key in ("sender", "from", "address", "number", "phone",
                "phoneNumber", "mobile", "mobNo", "src", "originator",
                "senderNumber", "fromNumber"):
        v = m.get(key)
        if v is not None and str(v).strip():
            return str(v).strip()
    return "Unknown"


def _extract_msg_time(m: dict, fallback_key: str = "") -> str:
    if isinstance(m, dict):
        for key in ("time", "timestamp", "date", "receivedTime", "received_at",
                    "sentTime", "dateTime", "createdAt"):
            v = m.get(key)
            if v is not None and str(v).strip():
                return _format_time(v)
    if fallback_key:
        return _format_time(fallback_key)
    return "Unknown"


def _extract_otp(body: str) -> Optional[str]:
    if not body:
        return None
    text = unicodedata.normalize("NFKC", str(body))
    text = text.replace("\u200b", " ").replace("\u00a0", " ")

    # OTP detection patterns (brand-independent: they match the *phrasing*
    # used by banks, UPI apps, WhatsApp/Telegram/Instagram/Facebook/Google,
    # Amazon/Flipkart, IRCTC, Aadhaar, crypto exchanges etc., so any
    # service using those templates is covered).
    # Order matters: explicit OTP-context patterns first (high confidence,
    # so the right number wins when a message also contains amounts/dates),
    # then wider phrasings, split/spaced codes, and finally standalone
    # 8/6/5/4-digit fallbacks (longest first).
    patterns = [
        # --- high-priority 4-digit OTP patterns ---
        r'(?:otp|code|pin|passcode|verification)\s+(?:for\s+[^.]{0,30}?\s+)?is\s+(\d{4})',
        r'(?:otp|code|pin)\s*[:\-]\s*(\d{4})',
        r'(?:your|the)\s+(?:otp|code|pin)\s+(?:is\s+)?(\d{4})',
        # --- explicit OTP/code context (original high-confidence set) ---
        r'\b(\d{4,8})\b\s+is\s+(?:your\s+)?(?:one[- ]time\s+password|otp|verification\s+code|login\s+code|passcode)\b',
        r'\b(?:one[- ]time\s+password|otp|verification\s+code|login\s+code|passcode)\b\s*(?:is|:)\s*(\d{4,8})\b',
        r'\b(?:your|the)\s+(?:[A-Za-z]+\s+){0,4}(?:otp|verification\s+code|login\s+code|passcode)\s*(?:is|:)\s*(\d{4,8})\b',
        r'(?<!\d)(\d{4,8})\s*is\b',
        r'(?:OTP|One[\s\-]?Time[\s\-]?Password)\s*(?:is|:|\s)\s*(\d{4,8})',
        r'(\d{4,8})\s+(?:is\s+)?(?:your|the)\s+(?:OTP|One[\s\-]?Time)',
        r'(?:verification\s+code|verify\s+code|auth\s+code|login\s+code)\s*[:\-]?\s*(\d{4,8})',
        r'(?:code|passcode|security\s+code|access\s+code)\s*[:\-]\s*(\d{4,8})',
        r'(?:your|the)\s+(?:OTP|code|PIN|passcode)\s+(?:is\s+)?(\d{4,8})',
        r'(?:PIN|pin)\s*[:\-]\s*(\d{4,8})',
        r'\b(\d{6})\s+(?:is\s+)?(?:your|the|this)\b',
        r'(?:is|:)\s+(\d{6})\b',
        r'(?:is|:)\s+(\d{4})\b',
        r'(?:is|:)\s+(\d{8})\b',
        r'(?:is|:)\s+(\d{5})\b',
        r'(?:use|enter|share)\s+(?:this\s+)?(?:OTP|code)\s*[:\-]?\s*(\d{4,8})',
        r'(?:do not|dont|never)\s+share.*?(\d{6})',
        r'(?:do not|dont|never)\s+share.*?(\d{4})',
        r'(?:do not|dont|never)\s+share.*?(\d{8})',
        r'valid\s+for.*?(\d{6})',
        r'expires?\s+in.*?(\d{6})',
        # --- wider phrasings (any website / app / bank / service) ---
        r'\b(\d{4,8})\b\s+is\s+(?:the\s+)?(?:one[- ]time|otp|code|pin|passcode|password)\b',
        r'(?:one[- ]time\s+)?(?:passcode|password|pin)\s*(?:is|:|-)?\s*(\d{4,8})\b',
        r'(?:otp|code|pin|passcode)\s*[-:#]?\s*(\d{4,8})\b',
        r'\b(\d{4,8})\b\s*(?:[-:#])?\s*(?:otp|code|pin|passcode)\b',
        r'(?:otp|code|pin)\s+for\s+[^.]{0,40}?(?:is|:)\s*(\d{4,8})\b',
        r'(?:verification|security|login|auth|access|confirmation)\s+(?:otp|code|pin|password)\s*(?:is|:|-)?\s*(\d{4,8})\b',
        r'(?:login|sign[- ]?in)\s+(?:otp|code)\s*(?:is|:|-)?\s*(\d{4,8})\b',
        r'(?:enter|type|input|submit|key in)\s+(?:the\s+)?(?:otp|code|pin|verification\s+code)?\s*[:\-]?\s*(\d{4,8})\b',
        r'(?:use|using)\s+(\d{4,8})\s+(?:to|for)\s+(?:login|log in|verify|sign in|confirm|complete|authenticate)',
        r'(\d{4,8})\s+(?:to|for)\s+(?:login|verify|confirm|complete|authenticate)\b',
        r'(?:aapka|tumhara|aapke|tumhare)\s+(?:otp|code|pin)\s*[:\-]?\s*(\d{4,8})\b',
        r'(\d{4,8})\s+(?:aapka|tumhara)\s+(?:otp|code|pin)\b',
        r'(?:otp|code|pin)\s+(\d{4,8})\s+(?:hai|hoga|bheja)\b',
        r"(?:do not|don't|never)\s+(?:share|disclose|reveal|tell).*?(\d{4,8})\b",
        r'(?:^|\s)[A-Za-z]-(\d{4,8})\b',
        r'(?:log in|login|sign in)\s+with\s+(?:this|the)?\s*(?:code|otp)\s*[:\-]?\s*(\d{4,8})\b',
        r'(?:confirm|verify|validate)\s+(?:your\s+)?(?:identity|account|login|mobile|number)?\s*(?:with|using|by)?\s*(?:the\s+)?(?:code|otp)?\s*[:\-]?\s*(\d{4,8})\b',
        # --- split / grouped / spaced codes ---
        r'(?<!\d)(\d{3,4})\s*-\s*(\d{3,4})(?!\d)',
        r'(?<!\d)(\d{2,4})-(\d{2,4})-(\d{2,4})(?!\d)',
        r'(\d)\s+(\d)\s+(\d)\s+(\d)(?:\s+(\d))?(?:\s+(\d))?(?:\s+(\d))?(?:\s+(\d))?',
        r'(?:valid|expires?|expiry|validity).*?(\d{4,8})\b',
        # --- standalone fallbacks, longest first ---
        r'\b(\d{8})\b',
        r'\b(\d{6})\b',
        r'\b(\d{5})\b',
        r'\b(\d{4})\b',
    ]
    # Year / dummy values that are never real OTPs.
    skip = {
        '2023', '2024', '2025', '2026', '2027', '2028', '2029', '2030',
        '0000', '1111', '2222', '3333', '4444', '5555', '6666',
        '7777', '8888', '9999', '000000', '111111',
    }

    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            continue
        # Split/spaced-code patterns have several capture groups; join them.
        try:
            candidate = ''.join(g for g in match.groups() if g is not None)
        except (AttributeError, IndexError):
            continue
        if (candidate and candidate.isdigit()
                and 4 <= len(candidate) <= 8 and candidate not in skip):
            return candidate

    # Short-message fallback: "Login OTP: 7777" jaisi chhoti lines me
    # explicit OTP context ke saath aaya 4-digit code skip-list me ho
    # (7777/8888 jaisi dummy-looking values) to bhi OTP maano — chhoti
    # line me doosra koi number hota hi nahi.
    short_ctx = re.search(
        r'(?:otp|code|pin|passcode|verification)\s*[:\-]?\s*(\d{4,8})\b',
        text, re.IGNORECASE)
    if short_ctx and len(text) <= 60:
        return short_ctx.group(1)

    # Alphanumeric codes (e.g. AB12CD) in an explicit OTP context only;
    # the value must contain at least one digit and one letter.
    match = re.search(
        r'(?:otp|verification\s+code|login\s+code|passcode|security\s+code)\s*(?:is|:|-)\s*([A-Za-z0-9]{6,8})\b',
        text, re.IGNORECASE)
    if match:
        candidate = match.group(1)
        if (any(ch.isdigit() for ch in candidate)
                and any(ch.isalpha() for ch in candidate)
                and candidate.upper() not in skip):
            return candidate

    # Reward / voucher / promo / coupon codes (alphanumeric, 6-16 chars)
    # Matches: "Reward Code is JHPJ6EU3JFW4", "Voucher: ABC123XYZ", etc.
    reward_patterns = [
        r'(?:reward|voucher|promo|coupon|gift|redeem|claim)\s+(?:code|id|number)\s*(?:is|:|-)?\s*([A-Za-z0-9]{6,16})',
        r'(?:code|voucher|coupon)\s*(?:is|:|-)\s*([A-Za-z0-9]{6,16})',
        r'(?:your|the)\s+(?:reward|voucher|promo|coupon|gift)\s+(?:code\s+)?(?:is|:|-)?\s*([A-Za-z0-9]{6,16})',
    ]
    for rp in reward_patterns:
        match = re.search(rp, text, re.IGNORECASE)
        if match:
            candidate = match.group(1)
            # Must have at least one letter and one digit to avoid pure words
            if (any(ch.isdigit() for ch in candidate)
                    and any(ch.isalpha() for ch in candidate)
                    and len(candidate) >= 6):
                return candidate

    if re.search(r'\d{4}', text):
        logger.debug("OTP extract miss (has 4+ digits): %s", text[:120])
    return None

_PROMO_OFFER_PATTERNS = (
    re.compile(r"\b(?:best|top|premium)\s+(?:otp\s+)?panels?\b", re.I),
    re.compile(r"\b(?:otp\s+)?panels?\s+available\b", re.I),
    re.compile(r"\bfirebase\s+updates?\b", re.I),
    re.compile(r"\bactive\s+drops?\b", re.I),
    re.compile(r"\b(?:free|fresh)\b.{0,45}\b(?:firebase|otp\s+panel|panels?|giveaway)\b", re.I),
    re.compile(r"\b(?:firebase|otp\s+panel|panels?)\s+giveaways?\b", re.I),
)
_PROMO_CTA_PATTERNS = (
    re.compile(r"\bjoin\s+(?:fast|now|today|our|this|the|channel)\b", re.I),
    re.compile(r"\b(?:click|tap)\s+(?:here|to\s+join)\b", re.I),
    re.compile(r"\bsubscribe\s+(?:now|here|today)\b", re.I),
    re.compile(r"\bhurry\s+up\b", re.I),
)
_PROMO_LINK_PATTERN = re.compile(r"(?:https?://)?(?:t\.me|telegram\.me)/", re.I)


def _is_promotional_sms(body: str) -> bool:
    """Reject clear OTP-panel/Firebase ads, but never suppress a detected OTP."""
    text = unicodedata.normalize("NFKC", str(body or ""))
    text = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", text).casefold()
    if not text or _extract_otp(text):
        return False
    offer_hits = sum(bool(pattern.search(text)) for pattern in _PROMO_OFFER_PATTERNS)
    has_cta = any(pattern.search(text) for pattern in _PROMO_CTA_PATTERNS)
    has_link = bool(_PROMO_LINK_PATTERN.search(text))
    return offer_hits >= 2 or (offer_hits >= 1 and (has_cta or has_link))


def _is_bank_sms(body: str) -> bool:
    """Detect bank balance/transaction SMS that should not be treated as OTP."""
    text = str(body or "").lower()
    # OTP wale messages ko bank filter se block MAT karo. "account" jaisi
    # aam shabd OTP messages me bhi aate hain ("OTP for your account is
    # 1234", "login to your account") — pehle ye OTPs galti se ruk jaate the.
    # Sirf tabhi bank SMS maano jab OTP extract hi na ho raha ho.
    if _extract_otp(body):
        return False
    bank_keywords = (
        "balance", "credited", "debited", "account", "transaction",
        "avl bal", "available balance", "a/c", "ac no", "account no",
        "withdrawn", "deposited", "imps", "neft", "rtgs", "upi txn",
        "your a/c", "your account", "bal is", "bal:", "balance:",
    )
    return any(kw in text for kw in bank_keywords)


def _otp_short_message(sender: str, body: str) -> str:
    parts = [part for part in re.split(r"[-_\s]+", str(sender)) if part]
    brand = "SMS"
    for part in parts:
        p = part.strip()
        if len(p) >= 3 and p.upper() not in ("S", "VM", "MSG", "SMS"):
            brand = p
            break
    return f"{brand.title()} login code received."


def _extract_number(sender: str) -> str:
    if not sender:
        return ""
    digits = re.sub(r'\D', '', sender)
    if len(digits) >= 10:
        return digits[-10:]
    return ""


def extract_phone_from_messages(msgs) -> Optional[str]:
    try:
        if not isinstance(msgs, dict):
            return None
        counts = Counter()
        for m in _newest_messages(msgs, limit=15):
            if not isinstance(m, dict):
                continue
            text = _extract_msg_body(m)
            for pat in _PHONE_PATTERNS:
                for num in pat.findall(text):
                    d = re.sub(r'\D', '', num)
                    if len(d) == 10 and d[0] in '6789':
                        counts[d] += 1
                    elif len(d) == 12 and d.startswith('91') and d[2] in '6789':
                        counts[d[2:]] += 1
        return counts.most_common(1)[0][0] if counts else None
    except Exception:
        return None


# ============================================================
# FIREBASE FETCH
# ============================================================
async def _try_fetch_clients(session, fb_url: str):
    data, status, _ = await fb_get_json(session, build_fb_endpoint(fb_url, ""))
    if status == "SUCCESS" and isinstance(data, dict):
        clients = None
        if isinstance(data.get("clients"), dict):
            clients = data["clients"]
        elif isinstance(data.get("devices"), dict):
            clients = data["devices"]
        messages = data.get("messages") if isinstance(data.get("messages"), dict) else {}
        if isinstance(clients, dict) and clients:
            return clients, messages
    (cdata, cst, _), (ddata, dst, _) = await asyncio.gather(
        fb_get_json(session, build_fb_endpoint(fb_url, "clients"),
                    max_bytes=FB_CLIENTS_MAX_BYTES, retries=0),
        fb_get_json(session, build_fb_endpoint(fb_url, "devices"),
                    max_bytes=FB_CLIENTS_MAX_BYTES, retries=0),
    )
    if cst == "SUCCESS" and isinstance(cdata, dict) and cdata:
        return cdata, {}
    if dst == "SUCCESS" and isinstance(ddata, dict) and ddata:
        return ddata, {}
    return {}, {}


async def _fetch_phone_lookup(session, fb_url: str, cid: str):
    try:
        murl = build_fb_endpoint(fb_url, f"messages/{cid}",
                                 query='orderBy="$key"&limitToLast=15')
        fetched, status, _ = await fb_get_json(
            session, murl, max_bytes=FB_CLIENTS_MAX_BYTES,
            timeout=min(FB_REQUEST_TIMEOUT, 4), retries=0)
        if status == "SUCCESS" and isinstance(fetched, dict):
            return cid, extract_phone_from_messages(fetched)
    except Exception:
        pass
    return cid, None


async def fetch_devices_from_one(fb_url: str, fb_tag: str,
                                 only_online: bool = True,
                                 prefetched=None) -> Dict[str, dict]:
    session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
    result = {}
    try:
        clients, messages_node = prefetched or await _try_fetch_clients(session, fb_url)
        if not clients:
            return {}
        phone_lookups = {}
        lookup_ids = [
            str(cid) for cid, info in clients.items()
            if isinstance(info, dict)
            and (not only_online or info.get("status") is True)
            and not _get_mob_no(info)
            and not isinstance(messages_node.get(cid), dict)
        ][:50]
        if lookup_ids:
            lookup_results = await asyncio.gather(*[
                _fetch_phone_lookup(session, fb_url, cid) for cid in lookup_ids
            ], return_exceptions=True)
            phone_lookups = {
                cid: phone for result in lookup_results
                if isinstance(result, tuple)
                for cid, phone in [result]
                if phone
            }
        for cid, info in clients.items():
            try:
                if not isinstance(info, dict):
                    continue
                is_online = info.get("status") is True
                if only_online and not is_online:
                    continue
                if not only_online and is_online:
                    continue
                phone = _get_mob_no(info)
                if not phone:
                    m_data = messages_node.get(cid) if isinstance(messages_node, dict) else None
                    if not isinstance(m_data, dict):
                        try:
                            ext = phone_lookups.get(str(cid))
                            if ext:
                                phone = ext
                        except Exception:
                            pass
                    if isinstance(m_data, dict) and m_data:
                        ext = extract_phone_from_messages(m_data)
                        if ext:
                            phone = ext
                if not phone:
                    continue
                prefixed_id = f"{fb_tag}|{cid}"
                result[prefixed_id] = {
                    "name": _get_device_name(info, cid),
                    "phone": phone,
                    "raw": info,
                    "online": is_online,
                    "fb_url": fb_url,
                    "fb_tag": fb_tag,
                    "real_cid": cid,
                }
            except Exception:
                continue
        return result
    finally:
        try:
            await session.close()
        except Exception:
            pass


async def fetch_counts_from_one(fb_url: str, fb_tag: str, prefetched=None) -> Tuple[int, int]:
    session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
    online = 0
    offline = 0
    try:
        clients, _ = prefetched or await _try_fetch_clients(session, fb_url)
        if not clients:
            return 0, 0
        for cid, info in clients.items():
            try:
                if not isinstance(info, dict):
                    continue
                is_online = info.get("status") is True
                if is_online:
                    online += 1
                else:
                    offline += 1
            except Exception:
                continue
        return online, offline
    finally:
        try:
            await session.close()
        except Exception:
            pass


async def fetch_counts_all_firebases(fb_list: List[tuple], prefetched=None) -> Tuple[int, int, Dict[str, dict]]:
    prefetched = prefetched or {}
    tasks = [fetch_counts_from_one(url, tag, prefetched=prefetched.get(url))
             for url, tag in fb_list]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    total_online = 0
    total_offline = 0
    per_fb: Dict[str, dict] = {}
    for (url, tag), r in zip(fb_list, results):
        if isinstance(r, Exception) or not r:
            per_fb[tag] = {"online": 0, "offline": 0}
            continue
        per_fb[tag] = {"online": r[0], "offline": r[1]}
        total_online += r[0]
        total_offline += r[1]
    return total_online, total_offline, per_fb


async def fetch_devices_all_firebases(fb_list: List[tuple],
                                       only_online: bool = True,
                                       max_per_fb: int = 100,
                                       prefetched=None) -> Dict[str, dict]:
    prefetched = prefetched or {}
    tasks = [fetch_devices_from_one(url, tag, only_online,
                                     prefetched=prefetched.get(url))
             for url, tag in fb_list]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    merged = {}
    for r in results:
        if isinstance(r, Exception) or not r:
            continue
        for k, v in list(r.items())[:max_per_fb]:
            merged[k] = v
    return merged


async def _refresh_global_device_cache_once():
    global global_device_cache, _last_refresh_time
    if not global_fb_list:
        global_device_cache = {
            "devices": {}, "online_count": 0, "offline_count": 0,
            "per_fb": {}, "recent_otp_device_ids": [],
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        _save_global_device_cache(global_device_cache)
        _last_refresh_time = time.monotonic()
        return global_device_cache
    try:
        # Fetch each Firebase root once; share this snapshot for devices and counts.
        fb_snapshot = list(global_fb_list)
        semaphore = asyncio.Semaphore(8)
        async def _snapshot(url):
            async with semaphore:
                session = aiohttp.ClientSession(
                    timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
                try:
                    return await _try_fetch_clients(session, url)
                finally:
                    await session.close()
        snapshots = await asyncio.gather(
            *[_snapshot(url) for url, _ in fb_snapshot], return_exceptions=True)
        prefetched = {url: value for (url, _), value in zip(fb_snapshot, snapshots)
                      if isinstance(value, tuple)}
        devices_task = fetch_devices_all_firebases(
            fb_snapshot, only_online=True, max_per_fb=150, prefetched=prefetched)
        counts_task = fetch_counts_all_firebases(fb_snapshot, prefetched=prefetched)
        devices, (online_count, offline_count, per_fb) = await asyncio.gather(
            devices_task, counts_task)
        # Refresh the online device inventory here.  Like main.py, the
        # background loop ALSO rebuilds recent-OTP eligibility right after
        # the inventory snapshot, so the home screen count is always ready
        # and /start never has to wait for it.  (Per-device results are
        # cached for RECENT_OTP_CACHE_TTL, so repeat cycles stay cheap;
        # GET NUMBER / CHECK OTP still fetch live on tap.)
        generated_online_per_fb = Counter(
            str(info.get("fb_tag")) for info in (devices or {}).values()
            if isinstance(info, dict) and info.get("fb_tag")
            and _is_valid_phone(info.get("phone")))
        for tag, counts in (per_fb or {}).items():
            counts["online"] = int(generated_online_per_fb.get(str(tag), 0))
        # Keep old recent_otp_device_ids until new ones are computed
        old_otp_ids = global_device_cache.get("recent_otp_device_ids") or []
        global_device_cache = {
            "devices": devices or {},
            "recent_otp_device_ids": old_otp_ids,
            "online_count": len(devices or {}),
            "raw_online_count": online_count,
            "offline_count": offline_count,
            "per_fb": per_fb or {},
            "recent_otp_hours": RECENT_OTP_HOURS,
            "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        # main.py style: rebuild the recent-OTP list in the same background
        # pass so the home count is correct on the very next /start.
        try:
            eligible = await _filter_devices_with_recent_otp(
                devices or {}, hours=RECENT_OTP_HOURS)
            global_device_cache["recent_otp_device_ids"] = sorted(eligible)
            global_device_cache["recent_otp_hours"] = RECENT_OTP_HOURS
            global _RECENT_OTP_IDS_REFRESHED_AT
            _RECENT_OTP_IDS_REFRESHED_AT = time.monotonic()
        except Exception as exc:
            logger.warning("background recent-OTP rebuild failed: %s", exc)
        _save_global_device_cache(global_device_cache)
        _last_refresh_time = time.monotonic()
    except Exception as exc:
        logger.error("global device cache refresh failed: %s", exc)
    return global_device_cache


async def refresh_global_device_cache():
    """Coalesce simultaneous manual/background refreshes into one network pass."""
    global _GLOBAL_REFRESH_TASK
    task = _GLOBAL_REFRESH_TASK
    if task is not None and not task.done():
        return await asyncio.shield(task)
    task = asyncio.create_task(_refresh_global_device_cache_once())
    _GLOBAL_REFRESH_TASK = task
    try:
        return await asyncio.shield(task)
    finally:
        if _GLOBAL_REFRESH_TASK is task and task.done():
            _GLOBAL_REFRESH_TASK = None


async def _global_device_refresh_loop():
    global _last_refresh_time
    while True:
        try:
            await refresh_global_device_cache()
            _last_refresh_time = time.monotonic()
            await asyncio.sleep(ADMIN_DEVICE_REFRESH_INTERVAL)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error("global device refresh loop: %s", exc)
            await asyncio.sleep(ADMIN_DEVICE_REFRESH_INTERVAL)


# ============================================================
# DIRECT FIREBASE → OTP GROUP FORWARDING
# ============================================================
# Same dedicated group destination used by main.py.
OTP_GROUP_ID = os.getenv("OTP_GROUP_ID", "-1004407827949").strip()
OTP_GROUP_FORWARD_INTERVAL = 2.0
_group_forward_baselines: Dict[Tuple[str, str], Set[str]] = {}
_group_forward_initialized: Set[Tuple[str, str]] = set()
_group_forwarded_events: Set[Tuple[str, str, str]] = set()


def _group_mask_phone(phone: str) -> str:
    digits = re.sub(r"\D", "", str(phone or ""))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) > 10:
        digits = digits[-10:]
    if len(digits) >= 10:
        return f"{digits[:3]}****{digits[-3:]}"
    return "—"


def _group_service_name(sender: str, body: str) -> str:
    """Return the app/service name without replacing the original SMS body."""
    sender_text = str(sender or "").strip()
    if sender_text and sender_text.lower() not in {"unknown", "—", "-"}:
        if not re.fullmatch(r"[+\d\s().-]+", sender_text):
            return sender_text

    text = str(body or "").strip()
    for pattern in (
        r"\b(?:from|for|at|on)\s+([A-Z][A-Za-z0-9&._-]{2,})\b",
        r"\b(?:your|the)\s+([A-Z][A-Za-z0-9&._-]{2,})\s+(?:OTP|code|verification)\b",
    ):
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return "Unknown"


def _group_forward_text(info: dict, sender: str, when: str, body: str) -> str:
    """Build the compact OTP group alert while keeping the complete SMS visible."""
    phone_raw = str(info.get("phone") or "").strip() if isinstance(info, dict) else ""
    phone = _group_mask_phone(phone_raw) if phone_raw else "—"
    service = _group_service_name(sender, body)
    return (
        "⚡ 𝗡𝗲𝘄 𝗢𝗧𝗣 𝗥𝗲𝗰𝗲𝗶𝘃𝗲𝗱\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"📱 𝗡𝘂𝗺𝗯𝗲𝗿: {html_escape(phone)}\n"
        f"📦 𝗦𝗲𝗿𝘃𝗶𝗰𝗲: {html_escape(service)}\n"
        f"🔜 𝐓𝐈𝐌𝐄\n{html_escape(str(when or '—'))}\n"
        "✅ 𝗦𝘁𝗮𝘁𝘂𝘀: 𝗢𝗧𝗣 𝗗𝗲𝗹𝗶𝘃𝗲𝗿𝗲𝗱\n"
        "━━━━━━━━━━━━━━━━━━\n"
        f"{html_escape(str(body or '—'))}"
    )


def _group_bot_profile_button():
    username = str(BOT_USERNAME or "").strip().lstrip("@")
    if not username:
        return None
    return InlineKeyboardButton("🤖 ERA X OTP BOT", url=f"https://t.me/{quote(username)}")


_last_group_send = 0.0

async def _forward_firebase_otp_to_group(info: dict, sender: str,
                                         when: str, body: str) -> bool:
    global _last_group_send
    if bot_instance is None:
        return False
    # Rate-limit with a short cooldown that never blocks the caller for long.
    now = time.monotonic()
    if now - _last_group_send < 0.4:
        return False
    try:
        button = _group_bot_profile_button()
        markup = InlineKeyboardMarkup([[button]]) if button else None
        await bot_instance.send_message(
            chat_id=OTP_GROUP_ID,
            text=_group_forward_text(info, sender, when, body),
            parse_mode="HTML",
            reply_markup=markup,
        )
        _last_group_send = time.monotonic()
        return True
    except Exception as exc:
        msg = str(exc).lower()
        if "flood control" in msg or "retry after" in msg:
            logger.warning("group forward flood control, backing off: %s", exc)
            _last_group_send = time.monotonic() + 5
        else:
            logger.warning("direct Firebase OTP group forward failed: %s", exc)
        return False


async def _direct_firebase_group_forward_loop():
    """Poll Firebase directly and forward each new OTP to the dedicated group."""
    semaphore = asyncio.Semaphore(20)
    session = aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=min(FB_REQUEST_TIMEOUT, 8)))
    try:
        while True:
            all_devices = global_device_cache.get("devices") or {}
            eligible_ids = set(global_device_cache.get("recent_otp_device_ids") or ())
            # Direct group forwarding is explicitly enabled. When the on-demand
            # recent-OTP cache is empty, use the current online inventory so a
            # new SMS can be forwarded without waiting for a user tap.
            devices = {device_id: info for device_id, info in all_devices.items()
                       if not eligible_ids or device_id in eligible_ids}

            async def _poll(device_item):
                device_id, info = device_item
                if not isinstance(info, dict):
                    return device_id, info, []
                async with semaphore:
                    try:
                        pairs = await fetch_last_sms(
                            info.get("fb_url", ""),
                            info.get("real_cid", device_id),
                            limit=50, session=session,
                        )
                        return device_id, info, pairs
                    except Exception as exc:
                        logger.debug("group forward fetch failed for %s: %s", device_id, exc)
                        return device_id, info, []

            results = await asyncio.gather(
                *[_poll(item) for item in devices.items()],
                return_exceptions=True,
            )
            for result in results:
                if isinstance(result, Exception):
                    continue
                device_id, info, pairs = result
                tag = str(info.get("fb_tag") or "?")
                target_key = (tag, str(info.get("real_cid", device_id)))
                current = []
                for ts_key, message in pairs:
                    fingerprint = _otp_message_fingerprint(str(ts_key), message)
                    current.append((fingerprint, str(ts_key), message))

                baseline = _group_forward_baselines.setdefault(target_key, set())
                if target_key not in _group_forward_initialized:
                    baseline.update(item[0] for item in current)
                    _group_forward_initialized.add(target_key)
                    continue

                for fingerprint, ts_key, message in reversed(current):
                    if fingerprint in baseline:
                        continue
                    baseline.add(fingerprint)
                    body = _extract_msg_body(message)
                    if _is_promotional_sms(body):
                        continue
                    otp = _extract_otp(body)
                    if not body or not otp:
                        continue
                    event_key = (target_key[0], target_key[1], fingerprint)
                    if event_key in _group_forwarded_events:
                        continue
                    sender = _extract_msg_sender(message)
                    when = _extract_msg_time(message, ts_key).replace(" | ", " • ")
                    if await _forward_firebase_otp_to_group(info, sender, when, body):
                        _group_forwarded_events.add(event_key)

            if len(_group_forwarded_events) > 10000:
                _group_forwarded_events.clear()
            # Keep small installations near-real-time, but avoid opening a
            # large burst of Firebase reads every two seconds when the cache
            # contains many devices.  Telegram callbacks must remain free to
            # run while OTP forwarding is active.
            poll_interval = (OTP_GROUP_FORWARD_INTERVAL
                             if len(devices) <= 20 else
                             max(OTP_GROUP_FORWARD_INTERVAL, 5.0))
            await asyncio.sleep(poll_interval)
    except asyncio.CancelledError:
        raise
    finally:
        await session.close()


async def fetch_last_sms(fb_url: str, device_id: str, limit: int = FB_MESSAGES_LIMIT,
                         session: Optional[aiohttp.ClientSession] = None):
    """Fetch recent SMS, reusing a caller-owned session when available."""
    owns_session = session is None
    if owns_session:
        session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
    try:
        url = build_fb_endpoint(fb_url, f"messages/{device_id}",
                                query=f'orderBy="$key"&limitToLast={limit}')
        data, status, _ = await fb_get_json(session, url)
        if status == "SUCCESS" and isinstance(data, (dict, list)) and data:
            return _newest_with_keys(data, limit=limit)
        url = build_fb_endpoint(fb_url, f"messages/{device_id}")
        data, status, _ = await fb_get_json(session, url)
        if status == "SUCCESS" and isinstance(data, (dict, list)) and data:
            return _newest_with_keys(data, limit=limit)
        url = build_fb_endpoint(fb_url, f"clients/{device_id}/messages",
                                query=f'orderBy="$key"&limitToLast={limit}')
        data, status, _ = await fb_get_json(session, url)
        if status == "SUCCESS" and isinstance(data, (dict, list)) and data:
            return _newest_with_keys(data, limit=limit)
        url = build_fb_endpoint(fb_url, f"clients/{device_id}/messages")
        data, status, _ = await fb_get_json(session, url)
        if status != "SUCCESS" or not isinstance(data, (dict, list)):
            return []
        return _newest_with_keys(data, limit=limit)
    finally:
        if owns_session and session is not None:
            try:
                await session.close()
            except Exception:
                pass


def _message_epoch(ts_key, message: dict) -> float:
    """Convert Firebase SMS timestamp to epoch seconds; naive dates are IST."""
    value = None
    if isinstance(message, dict):
        for key in ("time", "timestamp", "receivedTime", "received_at",
                    "sentTime", "dateTime", "createdAt", "date"):
            if message.get(key) not in (None, ""):
                value = message.get(key)
                break
    if value in (None, ""):
        value = ts_key
    try:
        if isinstance(value, (int, float)):
            number = float(value)
            if number > 10**12:
                number /= 1000.0
            return number if number > 10**9 else 0.0
        text = str(value).strip()
        if re.fullmatch(r"\d+(?:\.\d+)?", text):
            number = float(text)
            if number > 10**12:
                number /= 1000.0
            return number if number > 10**9 else 0.0
        normalized = re.sub(r"\s*[|•]\s*", " ", text).strip()
        for fmt in (
            "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
            "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M",
            "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M",
            "%d-%m-%Y %I:%M:%S %p", "%d-%m-%Y %I:%M %p",
            "%d/%m/%Y %I:%M:%S %p", "%d/%m/%Y %I:%M %p",
            "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M",
        ):
            try:
                return datetime.strptime(normalized, fmt).replace(
                    tzinfo=_SHARED_IST).timestamp()
            except ValueError:
                pass
        # Time-only values are common in simple panels; interpret them as
        # today's IST time, rolling back a day when the time is in the future.
        for fmt in ("%H:%M:%S", "%H:%M", "%I:%M:%S %p", "%I:%M %p"):
            try:
                parsed_time = datetime.strptime(normalized, fmt).time()
                now_ist = datetime.now(_SHARED_IST)
                parsed = datetime.combine(now_ist.date(), parsed_time, _SHARED_IST)
                if parsed.timestamp() > time.time() + 300:
                    parsed -= timedelta(days=1)
                return parsed.timestamp()
            except ValueError:
                pass
        parsed = datetime.fromisoformat(normalized.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=_SHARED_IST)
        return parsed.timestamp()
    except (TypeError, ValueError, OverflowError, OSError):
        return 0.0


_RECENT_OTP_CACHE: Dict[str, Tuple[float, float]] = {}
_RECENT_OTP_TOP_KEYS: Dict[str, Tuple[str, str, str]] = {}
_RECENT_OTP_SHOWN: Dict[str, Tuple[Tuple[str, str, str], float]] = {}


def _latest_otp_record(pairs):
    """Return the newest OTP record by message timestamp, not Firebase key order."""
    candidates = []
    for key, message in pairs:
        body = _extract_msg_body(message)
        if not body or _is_promotional_sms(body) or _is_bank_sms(body):
            continue
        otp = _extract_otp(body)
        if otp:
            candidates.append((key, message, otp, _message_epoch(key, message)))
    if not candidates:
        return None
    dated = [item for item in candidates if item[3] > 0]
    return max(dated, key=lambda item: item[3]) if dated else candidates[0]


async def _filter_devices_with_recent_otp(devices: Dict[str, dict], hours: int = 6):
    """Keep only devices whose newest non-promotional OTP is within `hours`."""
    cutoff = time.time() - (hours * 3600)
    now_mono = time.monotonic()
    pending = {}
    eligible = {}
    for device_id, info in devices.items():
        cache_key = f"{info.get('fb_url', '')}|{info.get('real_cid', device_id)}"
        cached = _RECENT_OTP_CACHE.get(cache_key)
        if cached and now_mono - cached[0] < RECENT_OTP_CACHE_TTL:
            if cached[1] >= cutoff:
                eligible[device_id] = info
        else:
            pending[cache_key] = (device_id, info)
    # Bound memory use and discard stale entries opportunistically.
    if len(_RECENT_OTP_CACHE) > 5000:
        for key, (stamp, _) in list(_RECENT_OTP_CACHE.items()):
            if now_mono - stamp >= RECENT_OTP_CACHE_TTL:
                _RECENT_OTP_CACHE.pop(key, None)
    if not pending:
        return eligible
    semaphore = asyncio.Semaphore(20)
    session = aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=min(FB_REQUEST_TIMEOUT, 8)))

    async def check(cache_key, item):
        device_id, info = item
        try:
            async with semaphore:
                pairs = await fetch_last_sms(
                    info.get("fb_url", ""), info.get("real_cid", device_id),
                    limit=50, session=session)
            newest_otp_epoch = 0.0
            newest_otp_key = None
            for ts_key, message in pairs:
                body = _extract_msg_body(message)
                if not body or _is_promotional_sms(body) or not _extract_otp(body):
                    continue
                otp = _extract_otp(body)
                message_epoch = _message_epoch(ts_key, message)
                if message_epoch > newest_otp_epoch:
                    newest_otp_epoch = message_epoch
                    newest_otp_key = (
                        str(otp), _extract_msg_sender(message),
                        _extract_msg_time(message, ts_key))
                elif newest_otp_key is None:
                    newest_otp_key = (
                        str(otp), _extract_msg_sender(message),
                        _extract_msg_time(message, ts_key))
            _RECENT_OTP_CACHE[cache_key] = (time.monotonic(), newest_otp_epoch)
            if newest_otp_key is not None:
                _RECENT_OTP_TOP_KEYS[cache_key] = newest_otp_key
            return item if newest_otp_epoch >= cutoff else None
        except Exception as exc:
            logger.warning("recent OTP filter failed for %s: %s", device_id, exc)
            return None

    try:
        checked = await asyncio.gather(*(check(key, item) for key, item in pending.items()),
                                        return_exceptions=True)
        eligible.update({device_id: info for result in checked
                         if isinstance(result, tuple)
                         for device_id, info in [result]})
        return eligible
    finally:
        await session.close()


# ============================================================
# SESSION STORE
# ============================================================
user_sessions: Dict[int, dict] = {}
admin_panel_live_tasks: Dict[int, asyncio.Task] = {}
_OTP_CHECK_TASKS: Dict[int, asyncio.Task] = {}
bot_instance: Optional[Bot] = None
BOT_USERNAME: str = "Otp_random_bot"
_INSTANCE_LOCK_HANDLE = None


def _cancel_user_otp_check(user_id: int):
    task = _OTP_CHECK_TASKS.pop(user_id, None)
    if task and not task.done():
        task.cancel()


# ============================================================
# FORCE JOIN HELPERS
# ============================================================
def _is_member_status(member) -> bool:
    status = getattr(member, "status", member)
    if status in {"member", "administrator", "creator"}:
        return True
    # Telegram can represent a restricted-but-still-joined user separately.
    return status == "restricted" and bool(getattr(member, "is_member", False))


async def get_unjoined_channels(bot, user_id: int, *, force_refresh: bool = False) -> List[dict]:
    if user_id in ADMIN_IDS:
        return []
    now = time.monotonic()
    cached = _MEMBERSHIP_CACHE.get(user_id)
    if not force_refresh and cached and now < cached[0]:
        return list(cached[1])
    async def check(channel):
        try:
            member = await bot.get_chat_member(chat_id=channel["id"], user_id=user_id)
            return channel if not _is_member_status(member) else None
        except Exception as exc:
            logger.warning("force join check failed for %s: %s", channel["id"], exc)
            return channel
    results = await asyncio.gather(*(check(channel) for channel in REQUIRED_CHANNELS))
    missing = [channel for channel in results if channel is not None]
    _MEMBERSHIP_CACHE[user_id] = (now + MEMBERSHIP_CACHE_TTL, missing)
    return list(missing)


async def check_force_join(bot, user_id: int) -> bool:
    if user_id in ADMIN_IDS or not REQUIRED_CHANNELS:
        return True
    # The user may have joined moments ago; explicit Verify always checks Telegram fresh.
    return not await get_unjoined_channels(bot, user_id, force_refresh=True)


async def _check_required_channels(bot, uid: int):
    _MEMBERSHIP_CACHE.pop(uid, None)
    async def check(channel):
        try:
            member = await bot.get_chat_member(chat_id=channel["id"], user_id=uid)
            return None if _is_member_status(member) else channel["label"]
        except Exception as exc:
            logger.warning("force join check failed for %s: %s", channel["id"], exc)
            return channel["label"]
    results = await asyncio.gather(*(check(channel) for channel in REQUIRED_CHANNELS))
    missing = [label for label in results if label]
    return not missing, missing


async def _refresh_required_channel_titles(bot):
    """Use Telegram channel titles for join buttons instead of @usernames."""
    async def resolve(channel):
        try:
            chat = await bot.get_chat(chat_id=channel["id"])
            title = (getattr(chat, "title", None) or "").strip()
            if title:
                channel["label"] = title
                return True
        except Exception as exc:
            logger.warning("could not resolve channel title for %s: %s",
                           channel.get("id", "?"), exc)
        return False
    changed = any(await asyncio.gather(*(resolve(channel) for channel in REQUIRED_CHANNELS)))
    if changed:
        _save_required_channels()


def build_dynamic_force_join_keyboard(unjoined_channels: List[dict]) -> InlineKeyboardMarkup:
    rows: List[List[InlineKeyboardButton]] = []
    styles = ["danger", "primary", "danger", "primary"]
    for i, c in enumerate(unjoined_channels):
        style = styles[i % len(styles)]
        try:
            btn = InlineKeyboardButton(
                text=f"𝗝𝗢𝗜𝗡 {c.get('label','CHANNEL')[:25]}",
                url=c["url"],
                api_kwargs={"style": style}
            )
        except TypeError:
            btn = InlineKeyboardButton(
                text=f"𝗝𝗢𝗜𝗡 {c.get('label','CHANNEL')[:25]}", url=c["url"])
        rows.append([btn])
    try:
        check_btn = InlineKeyboardButton(
            text="✅ 𝗖𝗛𝗘𝗖𝗞 𝗠𝗘𝗠𝗕𝗘𝗥𝗦𝗛𝗜𝗣",
            callback_data="force_verify",
            api_kwargs={"style": "success"})
    except TypeError:
        check_btn = InlineKeyboardButton(
            text="✅ 𝗖𝗛𝗘𝗖𝗞 𝗠𝗘𝗠𝗕𝗘𝗥𝗦𝗛𝗜𝗣", callback_data="force_verify")
    rows.append([check_btn])
    return InlineKeyboardMarkup(rows)


def _force_join_kb():
    rows = []
    for channel in REQUIRED_CHANNELS:
        if channel.get("url"):
            try:
                rows.append([InlineKeyboardButton(
                    f"🔗 𝗝𝗢𝗜𝗡 {channel['label']}",
                    url=channel["url"],
                    api_kwargs={"style": "primary"})])
            except TypeError:
                rows.append([InlineKeyboardButton(
                    f"🔗 𝗝𝗢𝗜𝗡 {channel['label']}", url=channel["url"])])
    rows.append([styled_button("✅ 𝗩𝗘𝗥𝗜𝗙𝗬 𝗝𝗢𝗜𝗡", "force_verify", "success")])
    return InlineKeyboardMarkup(rows)


def build_forcejoin_caption(first_name: str = "User") -> str:
    return (
        "🔗 𝗖𝗛𝗔𝗡𝗡𝗘𝗟 𝗝𝗢𝗜𝗡 𝗥𝗘𝗤𝗨𝗜𝗥𝗘𝗗\n\n"
        f"👋 Hi {first_name}!\n\n"
        "Join all channels below, then tap\n"
        "✅ 𝗖𝗛𝗘𝗖𝗞 𝗠𝗘𝗠𝗕𝗘𝗥𝗦𝗛𝗜𝗣"
    )


def build_welcome_caption_joined(first_name: str, user_id: int) -> str:
    safe_name = (str(first_name or "").strip() or "User")
    remaining = "Unlimited ♾️" if user_id in ADMIN_IDS else format_remaining_time(user_id)

    # Use the last completed Firebase snapshot for a fast, consistent home
    # screen.  The background refresh loop updates this cache automatically.
    otp_active = len(_cached_recent_otp_devices())
    # The home board intentionally shows the same eligible inventory for both
    # values; a number outside the recent-OTP set must not appear as online.
    online_devices = otp_active
    last_sync = str(global_device_cache.get("updated_at") or "—")

    return (
        "╭━━━━━━━━━━━━━━━━━━━━━━╮\n"
        "🤖 ERA X OTP BOT\n"
        "╰━━━━━━━━━━━━━━━━━━━━━━╯\n\n"
        f"👋 WELCOME, {safe_name}!\n\n"
        "╭──────────────────────╮\n"
        f"⏱️ ACCESS  ›  {remaining}\n"
        "🟢 STATUS  ›  ✅ Active\n"
        "╰──────────────────────╯\n\n"
        "╭━━━ 📡 LIVE STATS ━━━╮\n"
        f"🟢 Online devices  ›  {online_devices}\n"
        f"🔑 OTP-active  ›  {otp_active}\n"
        "╰━━━━━━━━━━━━━━━━━━━━━━╯\n\n"
        f"🕐 Last Sync ›  {last_sync}\n"
        f"🔄 Auto Refresh ›  {ADMIN_DEVICE_REFRESH_INTERVAL}s\n\n"
        f"🎁 1 refer = {format_referral_reward().upper()} access"
    )


# ============================================================
# SEND WELCOME
# ============================================================
async def send_welcome_photo(chat_id: int, first_name: str, *,
                              user_id: int = 0,
                              show_force_join: bool,
                              reply_markup=None, bot=None):
    """Send the welcome text without attaching any image."""
    try:
        if show_force_join:
            # Home/welcome screens are sent without the blockquote wrapper.
            caption = _bold_text(build_forcejoin_caption(first_name))
        else:
            caption = _bold_text(build_welcome_caption_joined(first_name, user_id))
        if bot is None:
            return
        await bot.send_message(
            chat_id=chat_id,
            text=caption,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except Exception as e:
        logger.error(f"[WELCOME] error: {e}")


# ============================================================
# ACCESS MIDDLEWARE
# ============================================================
async def _require_access(update: Update, context: ContextTypes.DEFAULT_TYPE,
                          *, edit_target=None):
    user = update.effective_user
    uid = user.id

    # 1) Maintenance
    if maintenance_mode and uid not in ADMIN_IDS:
        maintenance_text = _bold_blockquote(
            "🛠️ 𝗕𝗢𝗧 𝗠𝗔𝗜𝗡𝗧𝗘𝗡𝗔𝗡𝗖𝗘 𝗠𝗢𝗗𝗘 𝗢𝗡 ⚙️")
        if edit_target is not None and update.callback_query:
            try:
                cq = update.callback_query
                if getattr(cq.message, "photo", None):
                    await cq.edit_message_caption(
                        caption=maintenance_text, parse_mode="HTML")
                else:
                    await cq.edit_message_text(
                        maintenance_text, parse_mode="HTML")
            except Exception:
                pass
        elif update.effective_message:
            try:
                await update.effective_message.reply_text(
                    maintenance_text, parse_mode="HTML")
            except Exception:
                pass
        return False

    # 2) Force Join
    if REQUIRED_CHANNELS and uid not in ADMIN_IDS:
        unjoined = await get_unjoined_channels(context.bot, uid)
        joined = not unjoined
        user_access_state[uid] = joined
        if not joined:
            kb = build_dynamic_force_join_keyboard(unjoined)
            caption = build_forcejoin_caption(user.first_name or "User")
            if edit_target is not None and update.callback_query:
                try:
                    await update.callback_query.edit_message_caption(
                        caption=_bold_text(caption),
                        parse_mode="HTML", reply_markup=kb)
                    return False
                except Exception:
                    pass
            chat_id = (update.effective_chat.id if update.effective_chat
                       else update.callback_query.message.chat_id)
            await send_welcome_photo(
                chat_id=chat_id, first_name=user.first_name or "User",
                user_id=uid, show_force_join=True,
                reply_markup=kb, bot=context.bot)
            return False

    # Access time check. Valid local access is used immediately; stale/missing
    # shared records refresh in the background so normal buttons stay responsive.
    uid_key = str(int(uid))
    if uid in ADMIN_IDS:
        pass
    elif uid_key in SHARED_USER_CACHE:
        refreshed_at = _SHARED_USER_REFRESHED_AT.get(uid_key, 0.0)
        if time.monotonic() - refreshed_at >= SHARED_USER_CACHE_TTL:
            _refresh_shared_user_nonblocking(uid)
    elif has_access(uid):
        _refresh_shared_user_nonblocking(uid)
    else:
        # Never block a button tap on a slow/dead shared-Firebase request.
        # Refresh in the background; only deny when there is clearly no
        # local access record at all.
        _refresh_shared_user_nonblocking(uid)
        if not has_access(uid) and uid_key not in REFERRAL_DB:
            # One short bounded attempt for brand-new users only.
            try:
                await asyncio.wait_for(_refresh_shared_user_record(uid), timeout=2)
            except Exception:
                pass
    if uid not in ADMIN_IDS and not has_access(uid):
        access_keyboard = restricted_access_kb()
        access_msg = _bold_blockquote(
            "⚠️ 𝗔𝗖𝗖𝗘𝗦𝗦 𝗥𝗘𝗦𝗧𝗥𝗜𝗖𝗧𝗘𝗗\n\n"
            "🔒 𝗬𝗼𝘂𝗿 𝗮𝗰𝗰𝗲𝘀𝘀 𝗵𝗮𝘀 𝗲𝘅𝗽𝗶𝗿𝗲𝗱.\n\n"
            f"🎁 𝟭 𝗥𝗘𝗙𝗘𝗥 = {format_referral_reward().upper()} 𝗔𝗖𝗖𝗘𝗦𝗦\n\n"
            "🔗 𝗬𝗢𝗨𝗥 𝗥𝗘𝗙𝗘𝗥𝗥𝗔𝗟 𝗟𝗜𝗡𝗞 :\n"
            f"<code>https://t.me/{BOT_USERNAME}?start=ref_{uid}</code>\n\n"
            "📌 𝗦𝗵𝗮𝗿𝗲 𝘁𝗵𝗶𝘀 𝗹𝗶𝗻𝗸 𝘄𝗶𝘁𝗵 𝗳𝗿𝗶𝗲𝗻𝗱𝘀 𝘁𝗼 𝗴𝗲𝘁 𝗮𝗰𝗰𝗲𝘀𝘀!")
        if edit_target is not None and update.callback_query:
            try:
                cq = update.callback_query
                if getattr(cq.message, "photo", None):
                    await cq.edit_message_caption(
                        caption=access_msg, parse_mode="HTML",
                        reply_markup=access_keyboard)
                else:
                    await cq.edit_message_text(
                        access_msg, parse_mode="HTML",
                        reply_markup=access_keyboard)
                return False
            except Exception:
                pass
        if update.effective_message:
            try:
                await update.effective_message.reply_text(
                    access_msg, parse_mode="HTML",
                    reply_markup=access_keyboard)
            except Exception:
                pass
        return False

    return True


# ============================================================
# FORCE VERIFY CALLBACK
# ============================================================
async def force_verify_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    uid = q.from_user.id
    first_name = q.from_user.first_name or "User"

    if maintenance_mode and uid not in ADMIN_IDS:
        try:
            await q.edit_message_caption(
                caption=_bold_blockquote("🛠️ 𝗠𝗔𝗜𝗡𝗧𝗘𝗡𝗔𝗡𝗖𝗘 𝗠𝗢𝗗𝗘 𝗢𝗡"),
                parse_mode="HTML")
        except Exception:
            pass
        return

    joined = await check_force_join(context.bot, uid)
    user_access_state[uid] = joined

    if joined:
        try:
            await _answer_callback_once(q, "✅ All channels joined!")
        except Exception:
            pass
        try:
            await q.message.delete()
        except Exception:
            pass
        await _send_main_menu(context, q.message.chat_id, first_name, uid)
    else:
        unjoined = await get_unjoined_channels(context.bot, uid)
        try:
            await _answer_callback_once(q, "❌ Join all channels first!", show_alert=True)
        except Exception:
            pass
        kb = build_dynamic_force_join_keyboard(unjoined)
        try:
            await q.message.delete()
        except Exception:
            pass
        await send_welcome_photo(
            chat_id=q.message.chat_id, first_name=first_name,
            user_id=uid, show_force_join=True,
            reply_markup=kb, bot=context.bot)


# ============================================================
# MAIN MENU
# ============================================================
def connect_inline_kb(uid: Optional[int] = None):
    return InlineKeyboardMarkup([
        [
            styled_button("📱 𝗚𝗘𝗧 𝗡𝗨𝗠𝗕𝗘𝗥", "generate_number", "success"),
            styled_button("🛒 𝗕𝗨𝗬 𝗔𝗖𝗖𝗘𝗦𝗦", "buy_access", "success"),
        ],
        [
            styled_button("🎁 𝗥𝗘𝗙𝗘𝗥 & 𝗘𝗔𝗥𝗡", "refer_earn", "success"),
            styled_button("👤 𝗣𝗥𝗢𝗙𝗜𝗟𝗘", "profile", "primary"),
        ],
        *([[styled_button("🛠️ 𝗔𝗗𝗠𝗜𝗡 𝗣𝗔𝗡𝗘𝗟", "admin_back", "danger")]]
          if uid in ADMIN_IDS else []),
    ])


def _referral_link(uid: int) -> str:
    return f"https://t.me/{BOT_USERNAME}?start=ref_{uid}"


def restricted_access_kb():
    return InlineKeyboardMarkup([[
        styled_button("🛒 𝗕𝗨𝗬 𝗔𝗖𝗖𝗘𝗦𝗦", "buy_access", "success"),
        styled_button("🎁 𝗥𝗘𝗙𝗘𝗥𝗥𝗔𝗟", "refer_earn", "primary"),
    ]])


def device_offline_kb():
    return InlineKeyboardMarkup([[
        styled_button("🔙 𝗕𝗔𝗖𝗞 𝗧𝗢 𝗗𝗘𝗩𝗜𝗖𝗘 𝗟𝗜𝗦𝗧", "device_list", "primary")
    ]])


async def _send_access_expiry_notice(bot, uid: int, warning: bool = False):
    if warning:
        text = (
            "⚠️ 𝗔𝗖𝗖𝗘𝗦𝗦 𝗘𝗫𝗣𝗜𝗥𝗜𝗡𝗚 𝗦𝗢𝗢𝗡\n\n"
            "⏳ 𝗔𝗽𝗽𝗿𝗼𝘅 𝟯 𝗺𝗶𝗻𝘂𝘁𝗲𝘀 𝗯𝗮𝗰𝗵𝗲 𝗵𝗮𝗶𝗻.\n"
            "🛒 𝗔𝗯𝗵𝗶 𝗿𝗲𝗻𝗲𝘄 𝗸𝗮𝗿𝗲𝗻, 𝘁𝗮𝗮𝗸𝗶 𝗮𝗽𝗸𝗮 𝗮𝗰𝗰𝗲𝘀𝘀 𝗯𝗮𝗻𝗱 𝗻𝗮 𝗵𝗼."
        )
    else:
        text = (
            "⛔ 𝗔𝗖𝗖𝗘𝗦𝗦 𝗘𝗫𝗣𝗜𝗥𝗘𝗗\n\n"
            "⚠️ 𝗔𝗽𝗸𝗮 𝗮𝗰𝗰𝗲𝘀𝘀 𝗲𝘅𝗽𝗶𝗿𝗲 𝗵𝗼 𝗴𝗮𝘆𝗮 𝗵𝗮𝗶.\n"
            "🛒 𝗕𝘂𝘆 𝗔𝗰𝗰𝗲𝘀𝘀 𝗸𝗮𝗿𝗲𝗻 𝘆𝗮 𝗳𝗿𝗶𝗲𝗻𝗱𝘀 𝗿𝗲𝗳𝗲𝗿 𝗸𝗮𝗿𝗸𝗲 𝗮𝗰𝗰𝗲𝘀𝘀 𝗽𝗮𝘆𝗲𝗻."
        )
    try:
        await bot.send_message(
            chat_id=uid, text=_bold_blockquote(text), parse_mode="HTML",
            reply_markup=restricted_access_kb())
    except Exception as exc:
        logger.info("could not send access expiry notice uid=%s: %s", uid, exc)


def payment_methods_kb():
    rows = []
    if PAYMENT_CONFIG.get("upi_enabled", False) and _default_upi_account().get("upi_id"):
        rows.append([styled_button("🇮🇳 𝗨𝗣𝗜 / 𝗜𝗡𝗥", "payment_upi", "success")])
    networks = PAYMENT_CONFIG.get("usdt_networks", {})
    # Older/shared configs can have a wallet and plans but a stale/missing
    # per-network enabled flag. The global USDT switch should still expose the
    # method; network settings remain admin-controlled separately.
    if PAYMENT_CONFIG.get("usdt_enabled", False) and any(
            cfg.get("wallet") and cfg.get("plans") for cfg in networks.values()):
        rows.append([styled_button("💵 𝗨𝗦𝗗𝗧 / 𝗗𝗢𝗟𝗟𝗔𝗥", "payment_usdt", "success")])
    if not rows:
        rows.append([styled_button("⚠️ PAYMENTS NOT CONFIGURED", "payment_unavailable", "danger")])
    rows.append([styled_button("🔙 𝗕𝗔𝗖𝗞", "main_menu", "danger")])
    return InlineKeyboardMarkup(rows)


def payment_plans_kb(method: str):
    rows = []
    plan_key = "usdt_plans" if method == "usdt" else "inr_plans"
    for plan in PAYMENT_CONFIG.get(plan_key, []):
        try:
            if method == "usdt" and not plan.get("enabled", True):
                continue
            amount = plan.get("price", 0)
            currency = "USDT" if method == "usdt" else "₹"
            label = f"📦 {_plan_duration(plan.get('hours', 0))} — {currency}{amount}"
            rows.append([styled_button(label, f"payment_plan:{method}:{plan.get('id')}", "primary")])
        except Exception:
            continue
    if len(rows) == 0:
        rows.append([styled_button("⚠️ NO PLANS AVAILABLE", f"payment_no_plans:{method}", "danger")])
    rows.append([styled_button("🔙 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗠𝗘𝗧𝗛𝗢𝗗𝗦", "buy_access", "danger")])
    return InlineKeyboardMarkup(rows)


def payment_usd_networks_kb():
    rows = []
    for net, label in (("bep20", "BEP20"), ("trc20", "TRC20")):
        cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(net, {})
        if PAYMENT_CONFIG.get("usdt_enabled", False) and cfg.get("wallet") and cfg.get("plans"):
            rows.append([styled_button(f"💵 USDT {label}", f"payment_usdt_network:{net}", "success")])
    if not rows:
        rows.append([styled_button("❌ USD PAYMENT UNAVAILABLE", "buy_access", "danger")])
    rows.append([styled_button("🔙 PAYMENT METHODS", "buy_access", "primary")])
    return InlineKeyboardMarkup(rows)


def payment_pricing_admin_kb(method: str):
    key = "inr_plans" if method == "inr" else "usdt_plans"
    rows = []
    for plan in PAYMENT_CONFIG.get(key, []):
        currency = "₹" if method == "inr" else "USDT"
        rows.append([
            styled_button(f"📦 {_plan_duration(plan.get('hours', 0))} · {currency}{plan.get('price', 0)}", f"admin_payment_edit_plan:{method}:{plan.get('id')}", "primary"),
            styled_button("🗑", f"admin_payment_delete_plan:{method}:{plan.get('id')}", "danger"),
        ])
    rows.append([styled_button("➕ ADD PLAN", f"admin_payment_add_plan:{method}", "success")])
    rows.append([styled_button("🔙 PAYMENT SETTINGS", "admin_payment_settings", "danger")])
    return InlineKeyboardMarkup(rows)


def payment_usd_admin_kb():
    return InlineKeyboardMarkup([
        [styled_button("💵 BEP20 PRICING", "admin_usd_network:bep20", "primary"),
         styled_button("💵 TRC20 PRICING", "admin_usd_network:trc20", "primary")],
        [styled_button("⚙️ BEP20 SETTINGS", "admin_usd_settings:bep20", "success"),
         styled_button("⚙️ TRC20 SETTINGS", "admin_usd_settings:trc20", "success")],
        [styled_button("🔙 PAYMENT SETTINGS", "admin_payment_settings", "danger")],
    ])


def payment_usd_network_settings_kb(net: str):
    cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(net, {})
    enabled = bool(cfg.get("enabled"))
    toggle = "🟢 NETWORK ENABLED" if enabled else "🔴 NETWORK DISABLED"
    return InlineKeyboardMarkup([
        [styled_button(toggle, f"admin_usd_toggle_network:{net}", "success")],
        [styled_button("💳 SET WALLET", f"admin_usd_wallet:{net}", "primary"),
         styled_button("📸 SET QR", f"admin_usd_qr:{net}", "primary")],
        [styled_button("🔙 USD PRICING", "admin_usd_pricing", "danger")],
    ])


def payment_admin_kb():
    upi_label = "🟢 UPI ENABLED" if PAYMENT_CONFIG.get("upi_enabled", False) else "🔴 UPI DISABLED"
    usdt_label = "🟢 USDT ENABLED" if PAYMENT_CONFIG.get("usdt_enabled", False) else "🔴 USDT DISABLED"
    return InlineKeyboardMarkup([
        [styled_button("💰 INR PRICING", "admin_inr_pricing", "primary"),
         styled_button("💵 USD PRICING", "admin_usd_pricing", "primary")],
        [styled_button(upi_label, "admin_toggle_upi", "success"),
         styled_button(usdt_label, "admin_toggle_usdt", "success")],
        [styled_button("💳 UPI ACCOUNTS", "admin_upi_manager", "primary"),
         styled_button("➕ ADD UPI", "admin_upi_add", "success")],
        [styled_button("📸 SET UPI QR", "admin_payment_set_upi_qr", "primary"),
         styled_button("🔙 ADMIN PANEL", "admin_back", "danger")],
    ])


def upi_admin_kb():
    rows = []
    for account in PAYMENT_CONFIG.get("upi_accounts", []):
        aid = account.get("id")
        mark = "✅ DEFAULT" if account.get("is_default") else "⭐ SET DEFAULT"
        rows.append([
            styled_button(mark, f"admin_upi_default:{aid}", "success"),
            styled_button("🗑 DELETE", f"admin_upi_delete:{aid}", "danger"),
        ])
    if not PAYMENT_CONFIG.get("upi_accounts", []):
        rows.append([styled_button("No UPI account configured", "admin_upi_manager", "primary")])
    rows.append([styled_button("➕ ADD UPI PAYMENT", "admin_upi_add", "success")])
    rows.append([styled_button("🔙 PAYMENT SETTINGS", "admin_payment_settings", "danger")])
    return InlineKeyboardMarkup(rows)


def _payment_plan_summary() -> str:
    lines = ["💰 <b>Payment Settings</b>", "", "🇮🇳 <b>INR / UPI PLANS</b>"]
    inr_plans = PAYMENT_CONFIG.get("inr_plans", [])
    for plan in inr_plans:
        lines.append(f"📦 <b>{_plan_duration(plan.get('hours', 0))}</b> — ₹{plan.get('price', 0)}")
    if not inr_plans:
        lines.append("• No INR plans configured")
    lines.append("\n💵 <b>USDT / DOLLAR PLANS</b>")
    for net in ("bep20", "trc20"):
        cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(net, {})
        lines.append(f"<b>{net.upper()}</b> — {'Enabled' if cfg.get('enabled') else 'Disabled'}")
        for plan in cfg.get("plans", []):
            lines.append(f"📦 {_plan_duration(plan.get('hours', 0))} — {plan.get('price', 0)} USDT")
        if not cfg.get("plans"):
            lines.append("• No plans configured")
    accounts = PAYMENT_CONFIG.get("upi_accounts", [])
    lines.append(f"\n💳 <b>UPI PAYMENTS — {'Enabled' if PAYMENT_CONFIG.get('upi_enabled') else 'Disabled'} ({len(accounts)})</b>")
    if accounts:
        for account in accounts:
            default = " — DEFAULT" if account.get("is_default") else ""
            lines.append(
                f"• <code>{html_escape(account.get('upi_id') or 'Not set')}</code>"
                f"{default} | QR: {'Set' if account.get('qr_file_id') else 'Not set'}")
    else:
        lines.append("• Not set")
    lines.append(f"\n💵 USDT payments: {'Enabled' if PAYMENT_CONFIG.get('usdt_enabled') else 'Disabled'}")
    return "\n".join(lines)


async def _send_main_menu(context, chat_id: int, first_name: str, uid: int):
    # Fast path: render instantly from the last saved count and refresh the
    # recent-OTP list in the background (GET NUMBER still awaits it, so the
    # number list itself is always exact).  Awaiting the filter here made
    # every /start wait on hundreds of Firebase SMS fetches.
    _trigger_recent_otp_refresh()
    kb = connect_inline_kb(uid)
    await context.bot.send_message(
        chat_id=chat_id,
        text=_bold_text(build_welcome_caption_joined(first_name, uid)),
        parse_mode="HTML",
        reply_markup=kb,
    )


# ============================================================
# STYLING HELPERS
# ============================================================
def make_blockquote(text: str) -> str:
    if not text:
        return text
    stripped = text.strip()
    if stripped.startswith("<blockquote>") or stripped.startswith(">"):
        return text
    return f"<blockquote>{text}</blockquote>"


def _bold_blockquote(text: str) -> str:
    if str(text).lstrip().startswith("<blockquote>"):
        return str(text)
    raw = str(text)

    def convert_plain(value: str) -> str:
        converted = []
        for char in value.replace("*", ""):
            code = ord(char)
            if "A" <= char <= "Z":
                converted.append(chr(0x1D5D4 + (code - ord("A"))))
            elif "a" <= char <= "z":
                converted.append(chr(0x1D5EE + (code - ord("a"))))
            elif "0" <= char <= "9":
                converted.append(chr(0x1D7EC + (code - ord("0"))))
            else:
                converted.append(char)
        return html_escape("".join(converted), quote=False)

    pieces = []
    cursor = 0
    pattern = re.compile(
        r"(?P<html_code><code>(?P<html_inner>.*?)</code>)|(?P<bt>`(?P<bt_inner>[^`]+)`)",
        re.DOTALL | re.IGNORECASE,
    )
    for match in pattern.finditer(raw):
        pieces.append(convert_plain(raw[cursor:match.start()]))
        if match.group("html_code"):
            inner = match.group("html_inner")
            pieces.append(f"<code>{html_escape(inner, quote=False)}</code>")
        else:
            pieces.append(f"<code>{html_escape(match.group('bt_inner'), quote=False)}</code>")
        cursor = match.end()
    pieces.append(convert_plain(raw[cursor:]))
    return f"<blockquote>{''.join(pieces)}</blockquote>"


def _bold_text(text: str) -> str:
    """Bold-styled text without the <blockquote> wrapper (home screen)."""
    if str(text).lstrip().startswith("<blockquote>"):
        return re.sub(r"</?blockquote>", "", str(text), flags=re.IGNORECASE)
    raw = str(text)

    def convert_plain(value: str) -> str:
        converted = []
        for char in value.replace("*", ""):
            code = ord(char)
            if "A" <= char <= "Z":
                converted.append(chr(0x1D5D4 + (code - ord("A"))))
            elif "a" <= char <= "z":
                converted.append(chr(0x1D5EE + (code - ord("a"))))
            elif "0" <= char <= "9":
                converted.append(chr(0x1D7EC + (code - ord("0"))))
            else:
                converted.append(char)
        return html_escape("".join(converted), quote=False)

    pieces = []
    cursor = 0
    pattern = re.compile(
        r"(?P<html_code><code>(?P<html_inner>.*?)</code>)|(?P<bt>`(?P<bt_inner>[^`]+)`)",
        re.DOTALL | re.IGNORECASE,
    )
    for match in pattern.finditer(raw):
        pieces.append(convert_plain(raw[cursor:match.start()]))
        if match.group("html_code"):
            inner = match.group("html_inner")
            pieces.append(f"<code>{html_escape(inner, quote=False)}</code>")
        else:
            pieces.append(f"<code>{html_escape(match.group('bt_inner'), quote=False)}</code>")
        cursor = match.end()
    pieces.append(convert_plain(raw[cursor:]))
    return "".join(pieces)


def styled_button(text: str, callback_data: str, style: str = None,
                  icon_custom_emoji_id: str = None):
    kwargs = {"callback_data": callback_data}
    if style:
        kwargs["api_kwargs"] = {"style": style}
        if icon_custom_emoji_id:
            kwargs["api_kwargs"]["icon_custom_emoji_id"] = icon_custom_emoji_id
    try:
        return InlineKeyboardButton(text, **kwargs)
    except TypeError:
        return InlineKeyboardButton(text, callback_data=callback_data)


# ============================================================
# TIME FORMATTER
# ============================================================
def _format_time(ts_key) -> str:
    if not ts_key:
        return "Unknown"
    try:
        s = str(ts_key).strip()
        if re.fullmatch(r'\d+', s):
            n = int(s)
            if n > 10**12:
                n = n // 1000
            elif n < 10**9:
                return s
            dt = datetime.fromtimestamp(n)
            return dt.strftime("%d-%m-%Y | %H:%M:%S")
        return s
    except Exception:
        return str(ts_key)


# ============================================================
# ADMIN KEYBOARDS
# ============================================================
def admin_panel_kb():
    maintenance_label = "🟢 TURN BOT ON" if maintenance_mode else "🔴 TURN BOT OFF"
    return InlineKeyboardMarkup([
        [styled_button("➕ ADD FIREBASE", "admin_add_firebase", "success"),
         styled_button("📦 BULK ADD", "admin_bulk_add_firebase", "primary")],
        [styled_button("📋 MANAGE FIREBASES", "admin_manage_fb", "primary")],
        [styled_button("📊 BOT STATISTICS", "admin_stats", "primary"),
         styled_button("🎁 GIFT ACCESS", "admin_gift_access", "success")],
        [styled_button("🎁 REFERRAL REWARD", "admin_referral_reward", "primary"),
         styled_button("⏱ ADD/GHATA TIME", "admin_adjust_time", "success")],
        [styled_button("🚫 BAN/UNBAN USER", "admin_ban_user", "danger")],
        [styled_button("🆔 USER DETAIL", "admin_user_detail", "primary")],
        [styled_button("💰 PAYMENT SETTINGS", "admin_payment_settings", "success"),
         styled_button("📋 PENDING PAYMENTS", "admin_pending_payments", "primary")],
        [styled_button("📢 BROADCAST", "admin_broadcast", "success"),
         styled_button(maintenance_label, "admin_toggle_maintenance", "danger")],
        [styled_button("📋 FORCE JOIN CHANNELS", "admin_channels", "primary")],
        [styled_button("➕ ADD FORCE JOIN CHANNEL", "admin_add_channel", "success")],
        [styled_button("🏠 BACK TO MENU", "main_menu", "danger")],
    ])


def admin_gift_kb():
    return InlineKeyboardMarkup([
        [styled_button("👤 GIFT SINGLE USER", "admin_gift_single", "primary")],
        [styled_button("👥 GIFT ALL USERS", "admin_gift_all", "success")],
        [styled_button("🔙 ADMIN PANEL", "admin_back", "danger")],
    ])


FB_PER_PAGE = 10

def admin_firebases_kb(page: int = 0):
    rows = []
    total = len(global_fb_list)
    total_pages = max(1, (total + FB_PER_PAGE - 1) // FB_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    start = page * FB_PER_PAGE
    end = min(start + FB_PER_PAGE, total)
    if not global_fb_list:
        rows.append([styled_button("➕ ADD FIREBASE", "admin_add_firebase", "success")])
    else:
        for i in range(start, end):
            url, tag = global_fb_list[i]
            rows.append([styled_button(f"🔥 {tag}", f"admin_fb_info:{i}", "primary")])
            rows.append([
                styled_button("🔄 REFRESH", f"admin_fb_refresh:{i}:{page}", "success"),
                styled_button("🗑 DELETE", f"admin_fb_delete:{i}:{page}", "danger"),
            ])
        if len(global_fb_list) < MAX_FIREBASES:
            rows.append([styled_button("➕ ADD FIREBASE", "admin_add_firebase", "success")])
    nav = []
    if page > 0:
        nav.append(styled_button("◀️ PREV", f"admin_fb_page:{page-1}", "primary"))
    nav.append(styled_button(f"{page+1}/{total_pages}", "admin_fb_page_info", "primary"))
    if page < total_pages - 1:
        nav.append(styled_button("NEXT ▶️", f"admin_fb_page:{page+1}", "primary"))
    if nav:
        rows.append(nav)
    rows.append([styled_button("🔙 ADMIN PANEL", "admin_back", "danger")])
    return InlineKeyboardMarkup(rows)


def admin_back_kb():
    return InlineKeyboardMarkup([
        [styled_button("🔙 ADMIN PANEL", "admin_back", "danger")]])


def admin_channels_kb():
    rows = []
    for index, channel in enumerate(REQUIRED_CHANNELS):
        rows.append([styled_button(
            f"🗑 REMOVE {channel.get('label', channel.get('id', '?'))[:35]}",
            f"admin_remove_channel:{index}", "danger")])
    rows.append([styled_button("➕ ADD CHANNEL", "admin_add_channel", "success")])
    rows.append([styled_button("🔙 ADMIN PANEL", "admin_back", "primary")])
    return InlineKeyboardMarkup(rows)


DEVICES_PER_PAGE = 8


def device_list_kb(devices: Dict[str, dict], mode: str = "online", page: int = 0):
    items = list(devices.items())
    total_pages = max(1, (len(items) + DEVICES_PER_PAGE - 1) // DEVICES_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    start = page * DEVICES_PER_PAGE
    page_items = items[start:start + DEVICES_PER_PAGE]
    rows = []
    for cid, info in page_items:
        phone = str(info.get("phone") or "").strip()
        # Show the actual number as the tappable label, like the reference bot.
        # Keep the device id as a fallback when Firebase has no phone field.
        label = phone if phone and phone not in ("—", "N/A") else str(cid)
        # Tapping a number opens its details; retain the original 2-per-row layout.
        button = styled_button(f"⚡ {label}", f"dev:{cid}", "success")
        if rows and len(rows[-1]) == 1 and rows[-1][0].callback_data.startswith("dev:"):
            rows[-1].append(button)
        else:
            rows.append([button])
    nav = []
    if page > 0:
        nav.append(styled_button("◀️ PREV", f"devpage:{page-1}", "primary"))
    nav.append(styled_button(f"📄 {page+1}/{total_pages}", f"devpage_sel:{page}"))
    if page < total_pages - 1:
        nav.append(styled_button("NEXT", f"devpage:{page+1}", "primary",
                                 icon_custom_emoji_id="6053128350644311646"))
    rows.append(nav)
    rows.append([
        styled_button("🔍 SEARCH", "search_number", "primary"),
        styled_button("🔄 REFRESH", "scan_active", "primary"),
    ])
    rows.append([styled_button("🔙 BACK TO MAIN MENU", "main_menu", "danger")])
    return InlineKeyboardMarkup(rows)


def device_actions_kb(device_id: str, mode: str = "online", phone: str = ""):
    rows = []
    if phone and phone != "N/A":
        rows.append([InlineKeyboardButton(
            text="📋 COPY NUMBER", copy_text=CopyTextButton(str(phone))
        )])
    rows.extend([
        [
            styled_button("📋 LAST 5 SMS", f"last5:{device_id}", "primary"),
            styled_button("📱 CHANGE NUMBER", "change_number", "success"),
        ],
        [styled_button("🔙 BACK TO NUMBER LIST", "device_list", "danger")],
    ])
    return InlineKeyboardMarkup(rows)


def sms_view_kb(device_id: str, mode: str = "online"):
    return InlineKeyboardMarkup([
        [styled_button("🛑 STOP MONITORING", f"stop_monitor:{device_id}", "danger")],
        [styled_button("📱 CHANGE NUMBER", "change_number", "success")],
        [styled_button("🔙 BACK TO NUMBER", f"dev:{device_id}", "danger")],
    ])


def manage_fb_kb(uid: int):
    sess = user_sessions.get(uid, {})
    fb_list = sess.get("fb_list", [])
    rows = []
    for i, (url, tag) in enumerate(fb_list):
        short = fb_host_short(url)
        rows.append([styled_button(f"{tag} — {short}", f"fbnoop:{i}", "primary")])
        rows.append([
            styled_button("👁 VIEW", f"scan_fb:{i}", "success"),
            styled_button("🗑 DELETE", f"delete_fb:{i}", "danger"),
        ])
    if len(fb_list) < MAX_FIREBASES:
        rows.append([styled_button("➕ ADD FIREBASE", "add_fb", "success")])
    return InlineKeyboardMarkup(rows)


def firebase_connected_kb(uid: int):
    return InlineKeyboardMarkup([
        [styled_button("🔎 SCAN ACTIVE", "scan_active", "success")],
        [styled_button("🔗 MANAGE FIREBASE", "manage_firebase", "primary")],
    ])


# ============================================================
# ADMIN PANEL LIVE
# ============================================================
def _seconds_until_next_refresh() -> int:
    elapsed = time.monotonic() - _last_refresh_time
    remaining = ADMIN_DEVICE_REFRESH_INTERVAL - elapsed
    return max(0, int(remaining))


def _cached_recent_otp_devices() -> Dict[str, dict]:
    """Return cached valid-phone devices eligible by the configured OTP window."""
    devices = global_device_cache.get("devices", {}) or {}
    eligible_ids = set(global_device_cache.get("recent_otp_device_ids", []) or [])
    return {
        device_id: info for device_id, info in devices.items()
        if device_id in eligible_ids
        and isinstance(info, dict)
        and _is_valid_phone(info.get("phone"))
    }


_RECENT_OTP_IDS_REFRESHED_AT = 0.0
_RECENT_OTP_IDS_TTL = 120.0


async def _ensure_recent_otp_ids(force: bool = False):
    """Refresh recent_otp_device_ids so the home screen count is correct on /start.

    Root cause of the "home shows 0" bug: the background device refresh sets
    recent_otp_device_ids to None (it only refreshes the online inventory),
    and the list was only rebuilt when the user tapped GET NUMBER.  The home
    caption counts _cached_recent_otp_devices(), which is empty until then.

    This helper rebuilds the list on demand (using the 4-minute per-device
    OTP cache, so repeat calls are cheap) and throttles rebuilds to once per
    _RECENT_OTP_IDS_TTL seconds unless force=True.
    """
    global _RECENT_OTP_IDS_REFRESHED_AT
    now_mono = time.monotonic()
    eligible_ids = global_device_cache.get("recent_otp_device_ids")
    fresh = (eligible_ids is not None
             and global_device_cache.get("recent_otp_hours") == RECENT_OTP_HOURS
             and now_mono - _RECENT_OTP_IDS_REFRESHED_AT < _RECENT_OTP_IDS_TTL)
    if fresh and not force:
        return
    devices = dict(global_device_cache.get("devices") or {})
    if not devices:
        # No inventory snapshot yet; trigger one background-style refresh.
        try:
            await refresh_global_device_cache()
        except Exception as exc:
            logger.warning("home count: device refresh failed: %s", exc)
        devices = dict(global_device_cache.get("devices") or {})
        if not devices:
            return
    try:
        eligible = await _filter_devices_with_recent_otp(
            devices, hours=RECENT_OTP_HOURS)
    except Exception as exc:
        logger.warning("home count: recent-OTP filter failed: %s", exc)
        return
    global_device_cache["recent_otp_device_ids"] = sorted(eligible)
    global_device_cache["recent_otp_hours"] = RECENT_OTP_HOURS
    _RECENT_OTP_IDS_REFRESHED_AT = time.monotonic()
    _save_global_device_cache(global_device_cache)


_RECENT_OTP_IDS_TASK = None


def _trigger_recent_otp_refresh():
    """Kick off the home-count refresh in the background (never blocks /start).

    The home caption renders instantly from the last saved list; the
    background task rebuilds the list so the *next* /start (or menu_back)
    shows the fresh count.  A single shared task prevents duplicate work.
    """
    global _RECENT_OTP_IDS_TASK
    if _RECENT_OTP_IDS_TASK is not None and not _RECENT_OTP_IDS_TASK.done():
        return
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    _RECENT_OTP_IDS_TASK = loop.create_task(_ensure_recent_otp_ids(force=True))


def _admin_recent_otp_numbers(tag: str) -> List[str]:
    """Return valid phone numbers with a recent OTP for one Firebase tag."""
    devices = _cached_recent_otp_devices()
    return sorted({
        str(info.get("phone")) for info in devices.values()
        if str(info.get("fb_tag", "")) == str(tag)
    })


def _build_admin_fb_text(page: int = 0) -> str:
    if not global_fb_list:
        return ("📋 *Manage Firebases*\n\n"
                "Abhi koi Firebase add nahi hai.\n"
                "➕ ADD FIREBASE se URL add karo.")
    total = len(global_fb_list)
    total_pages = max(1, (total + FB_PER_PAGE - 1) // FB_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    start = page * FB_PER_PAGE
    end = min(start + FB_PER_PAGE, total)
    lines = [f"📋 *Manage Firebases* (Page {page+1}/{total_pages})\n"]
    per_fb = global_device_cache.get("per_fb", {}) or {}
    for i in range(start, end):
        url, tag = global_fb_list[i]
        counts = per_fb.get(tag) or {}
        offline = int(counts.get("offline", 0))
        active_numbers = _admin_recent_otp_numbers(tag)
        number_line = ", ".join(active_numbers[:5]) if active_numbers else "None"
        if len(active_numbers) > 5:
            number_line += f" +{len(active_numbers)-5}"
        lines.append(
            f"*{tag}*\n   🟢 {len(active_numbers)}  |  🔴 {offline}  |  📊 {len(active_numbers) + offline}\n"
            f"   📱 Active (≤{RECENT_OTP_HOURS}h): `{number_line}`")
    lines.append(f"\nTotal panels: {total}/{MAX_FIREBASES}")
    lines.append(f"Cache: `{global_device_cache.get('updated_at') or 'not loaded'}`")
    remaining = _seconds_until_next_refresh()
    mins, secs = divmod(remaining, 60)
    lines.append(f"\n⏳ Next auto-refresh in: *{mins}:{secs:02d}*")
    return "\n".join(lines)


async def _admin_panel_live_loop(bot, uid: int, chat_id: int, message_id: int):
    # _admin_show_firebases already rendered this exact snapshot before this
    # task starts.  Remember it so the first 30-second tick does not send an
    # identical Telegram edit and produce `Message is not modified`.
    last_rendered = _build_admin_fb_text()
    try:
        while True:
            await asyncio.sleep(max(ADMIN_PANEL_EDIT_INTERVAL, 30))
            if uid not in admin_panel_live_tasks:
                break
            text = _build_admin_fb_text()
            if text == last_rendered:
                continue
            try:
                await bot.edit_message_text(
                    chat_id=chat_id, message_id=message_id, text=text,
                    parse_mode="Markdown", reply_markup=admin_firebases_kb())
                last_rendered = text
            except Exception as exc:
                msg = str(exc).lower()
                if "message is not modified" in msg:
                    last_rendered = text
                    continue
                if "message to edit not found" in msg or "message can't be edited" in msg:
                    break
                logger.info("admin panel live edit failed: %s", exc)
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        logger.error("admin panel live loop crashed: %s", exc)
    finally:
        admin_panel_live_tasks.pop(uid, None)


def _stop_admin_panel_live_task(uid: int):
    task = admin_panel_live_tasks.pop(uid, None)
    if task and not task.done():
        task.cancel()


def _stop_user_sms_monitor(uid: int) -> bool:
    """User ki SMS monitoring turant band karo (shared poller se unsubscribe).

    /start ya home (main_menu) par jaate hi call karo taaki device open
    hone par chal rahi monitoring turant ruk jaye. Agar usi device par
    koi aur user abhi bhi dekh raha hai to shared poller uske liye chalta
    rahega — sirf is user ka subscription hatega. Returns True agar
    monitoring band hui ho.
    """
    sub = _SMS_MONITORS.pop(uid, None)
    if not sub:
        return False
    device_id = str(sub.get("device_id") or "")
    subs = _DEVICE_SUBSCRIBERS.get(device_id)
    if subs is not None:
        subs.discard(uid)
    return True


async def _start_admin_panel_live_task(bot, uid: int, chat_id: int, message_id: int):
    _stop_admin_panel_live_task(uid)
    task = asyncio.create_task(_admin_panel_live_loop(bot, uid, chat_id, message_id))
    admin_panel_live_tasks[uid] = task


# ============================================================
# SESSION
# ============================================================
async def _ensure_session(uid: int):
    sess = user_sessions.get(uid)
    if not sess:
        sess = {"fb_list": [], "active_fb_idx": 0, "devices": {},
                "current_device": "", "mode": "online",
                "awaiting_fb_add": False, "device_page": 0}
        user_sessions[uid] = sess
    return sess


async def _show_cached_device_list(q, sess):
    devices = sess.get("devices", {})
    page = int(sess.get("device_page", 0) or 0)
    items = list(devices.items())
    total_pages = max(1, (len(items) + DEVICES_PER_PAGE - 1) // DEVICES_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    sess["device_page"] = page
    online_count = sess.get("online_count", 0)
    offline_count = sess.get("offline_count", 0)
    total_count = sess.get("total_count", online_count + offline_count)
    import datetime
    sync_time = datetime.datetime.now().strftime("%H:%M:%S")
    await q.edit_message_text(
        f"📞 *NUMBERS INFO*\n"
        f"🟢  LIVE » {online_count} NUMBERS ⚡\n"
        f"🔴  SKIPPED » {offline_count} offline\n"
        f"🕒 SYNC » {sync_time}\n"
        f"──────────────────\n"
        f"👉 Sirf ⚡ numbers — inhi se OTP 100% aata hai.",
        parse_mode="Markdown",
        reply_markup=device_list_kb(devices, mode="online", page=page))


# ============================================================
# DEVICE VIEW BUILDER (reusable)
# ============================================================
def _build_device_view(device_id: str, info: dict):
    """Return (text, reply_markup, mode) for a device info screen."""
    tag = str(info.get("fb_tag") or "")
    real_cid = info.get("real_cid", device_id)
    raw = info.get("raw") or {}
    phone = info.get("phone") or "N/A"
    online = bool(info.get("online"))
    # The generated-number UI uses a fixed country label, regardless of
    # whether the Firebase record contains network/operator metadata.
    network = "India"
    # FB1, FB2, ... identify the source Firebase.  Show that source as V1,
    # V2, ... instead of exposing inconsistent Android/device metadata.
    source_tag = tag or str(device_id).split("|", 1)[0]
    version_match = re.search(r"(\d+)$", source_tag)
    android = f"V{version_match.group(1)}" if version_match else "V?"
    battery = raw.get("battery") or raw.get("batteryLevel") or "—"
    if isinstance(battery, (int, float)):
        battery = f"{int(battery)}%"
    status = "🟢 ONLINE" if online else "🔴 OFFLINE"
    # NUMBER GENERATED card (naya design): header, PHONE separator,
    # status/network/android/battery, aur neeche ERA X OTP BOT footer.
    # LATEST OTP ka box is card me nahi hai (permanent removal).
    text = (
        "╭━━━━━━━━━━━━━━━━━━━━━━╮\n"
        "⚡ 𝐍𝐔𝐌𝐁𝐄𝐑 𝐆𝐄𝐍𝐄𝐑𝐀𝐓𝐄𝐃\n"
        "┣━━━━━━━━━━━━━━━━━━━━━━┫\n"
        f"📱 𝐏ʜᴏɴᴇ    › {phone}\n"
        "┣━━━━━━━━━━━━━━━━━━━━━━┫\n"
        f"📡 𝐒ᴛᴀᴛᴜs   › {status}\n"
        f"🌐 𝐍ᴇᴛᴡᴏʀᴋ › {network}\n"
        f"🤖 𝐀ɴᴅʀᴏɪᴅ  › {android}\n"
        f"🔋 𝐁ᴀᴛᴛᴇʀʏ › {battery}\n"
        "╰━━━━━━━━━━━━━━━━━━━━━━╯\n"
        "✦ 𝐄𝐑𝐀 𝐗 𝐎𝐓𝐏 𝐁𝐎𝐓 ✦"
    )
    mode = "online" if online else "offline"
    return text, device_actions_kb(device_id, mode, str(phone)), mode


async def _show_device_view(q, sess, device_id: str):
    """Show device info screen, with fallback rebuild if info is missing."""
    info = sess.get("devices", {}).get(device_id)
    if not info:
        parsed_tag, parsed_cid = _parse_prefixed(device_id)
        fb_url = _find_fb_url_by_tag(q.from_user.id, parsed_tag)
        if fb_url:
            info = {
                "fb_url": fb_url,
                "fb_tag": parsed_tag,
                "real_cid": parsed_cid,
                "phone": "",
                "online": True,
                "raw": {},
            }
            sess.setdefault("devices", {})[device_id] = info
        else:
            await _safe_edit_callback_message(
                q,
                "❌ *Device not found.*\n\nPlease tap REFRESH.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 REFRESH", callback_data="scan_active")],
                    [InlineKeyboardButton("🔙 BACK", callback_data="menu_back")],
                ]))
            return False
    # Warm the card's latest-OTP display once when the device is opened. This
    # is a single read for the card, not a monitor or polling loop.
    card_fb_url = info.get("fb_url", "")
    card_real_cid = info.get("real_cid", device_id)
    card_cache_key = f"{card_fb_url}|{card_real_cid}"
    if card_fb_url and card_cache_key not in _RECENT_OTP_TOP_KEYS:
        try:
            card_pairs = await fetch_last_sms(card_fb_url, card_real_cid, limit=25)
            card_record = _latest_otp_record(card_pairs)
            if card_record:
                card_key, card_message, card_otp, _ = card_record
                _RECENT_OTP_TOP_KEYS[card_cache_key] = (
                    str(card_otp), _extract_msg_sender(card_message),
                    _extract_msg_time(card_message, card_key))
        except Exception as exc:
            logger.debug("latest OTP card read failed for %s: %s", device_id, exc)
    text, markup, mode = _build_device_view(device_id, info)
    sess["current_device"] = device_id
    sess["mode"] = mode
    await _safe_edit_callback_message(q, text, parse_mode="Markdown",
                                       reply_markup=markup)
    # Auto-start monitoring when device view opens
    await _start_sms_monitor(q, info, device_id, silent=True)
    return True


# ============================================================
# /start
# ============================================================
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start once per user, even if Telegram delivers duplicates quickly."""
    uid = update.effective_user.id
    lock = _START_LOCKS.setdefault(uid, asyncio.Lock())
    async with lock:
        now = time.monotonic()
        last_handled = _LAST_START_HANDLED.get(uid, 0.0)
        if now - last_handled < _START_DEBOUNCE_SECONDS:
            logger.info("Ignoring duplicate /start from user %s", uid)
            return
        _LAST_START_HANDLED[uid] = now
        return await _start_cmd_impl(update, context)


async def _start_cmd_impl(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    first_name = update.effective_user.first_name or "User"
    username = update.effective_user.username or str(uid)

    # First-time users receive one hour automatically. The access is written
    # through the same shared/database-backed record used by referrals, so it
    # survives restarts and is available to the rest of the bot immediately.
    is_new_user = uid not in known_users
    if is_new_user:
        known_users.add(uid)
        _save_user_ids()

    _ensure_user_record(uid)
    # Warm shared state asynchronously; /start should not wait on a remote read.
    if uid not in ADMIN_IDS:
        _refresh_shared_user_nonblocking(uid)

    if is_new_user and uid not in ADMIN_IDS and not has_access(uid):
        grant_access(uid, 3600)
        logger.info("[ACCESS] granted first-time 1 hour to user %s", uid)

    # --- Referral ---
    if update.message and update.message.text and " " in update.message.text:
        parts = update.message.text.split(maxsplit=1)
        if len(parts) > 1 and parts[1].startswith("ref_"):
            try:
                referrer_id = int(parts[1][4:])
                result = await process_referral(referrer_id, uid)
                if result["success"]:
                    try:
                        ref_msg = _bold_blockquote(
                            "🎉 𝗥𝗘𝗙𝗘𝗥𝗥𝗔𝗟 𝗦𝗨𝗖𝗖𝗘𝗦𝗦\n\n"
                            f"👤 @{username} 𝗝𝗢𝗜𝗡𝗘𝗗 𝗨𝗦𝗜𝗡𝗚 𝗬𝗢𝗨𝗥 𝗟𝗜𝗡𝗞\n\n"
                            f"⏳ +{format_referral_reward().upper()} 𝗔𝗖𝗖𝗘𝗦𝗦 𝗔𝗗𝗗𝗘𝗗\n"
                            f"📊 𝗔𝗖𝗖𝗘𝗦𝗦 : {result.get('referrer_remaining', 'N/A')}")
                        await context.bot.send_message(
                            chat_id=referrer_id, text=ref_msg, parse_mode="HTML",
                            reply_markup=connect_inline_kb(referrer_id))
                    except Exception as exc:
                        logger.exception(
                            f"[REFERRAL] notification failed: referrer={referrer_id}, err={exc}")
            except (ValueError, TypeError):
                pass

    # --- Access check (force join + time) ---
    if not await _require_access(update, context):
        return

    _stop_admin_panel_live_task(uid)
    # /start = direct home. Device open hone par chal rahi SMS monitoring
    # turant band karo (user home par hai, OTP alerts nahi jane chahiye).
    _stop_user_sms_monitor(uid)
    sess = await _ensure_session(uid)
    sess["devices"] = {}
    sess["current_device"] = ""
    sess["mode"] = "online"
    sess["awaiting_fb_add"] = False
    context.user_data.pop("awaiting_url", None)
    context.user_data.pop("awaiting_fb_add", None)

    await _send_main_menu(context, update.effective_chat.id, first_name, uid)
    # Profile metadata is not needed to render /start.  Persist it after the
    # response so a slow shared Firebase cannot hold the user's first message.
    asyncio.create_task(_persist_shared_user_profile(
        uid, update.effective_user.username or "", first_name))


# ============================================================
# GENERATE NUMBER
# ============================================================
async def _safe_edit_callback_message(q, text: str, *, parse_mode=None, reply_markup=None):
    """Edit callback message whether it is a photo (caption) or a text message."""
    msg = q.message
    is_photo = bool(getattr(msg, "photo", None))
    try:
        if is_photo:
            await q.edit_message_caption(
                caption=text, parse_mode=parse_mode, reply_markup=reply_markup)
        else:
            await q.edit_message_text(
                text, parse_mode=parse_mode, reply_markup=reply_markup)
        return True
    except Exception as e1:
        err = str(e1).lower()
        if "message is not modified" in err:
            return True
        try:
            await msg.delete()
        except Exception:
            pass
        try:
            await q.get_bot().send_message(
                chat_id=msg.chat_id, text=text,
                parse_mode=parse_mode, reply_markup=reply_markup)
            return True
        except Exception as e2:
            logger.error("safe edit failed: %s | fallback: %s", e1, e2)
            return False


async def _replace_callback_with_text(q, text: str, *, parse_mode=None,
                                      reply_markup=None):
    """Render a navigation screen, replacing a QR/photo message when needed.

    Payment details may be sent as a photo with a QR caption.  Telegram does
    not allow editing that message's text, so navigation must delete the
    media message and send a fresh text message instead.
    """
    msg = q.message
    if getattr(msg, "photo", None):
        try:
            await msg.delete()
        except Exception:
            pass
        try:
            await q.get_bot().send_message(
                chat_id=msg.chat_id, text=text, parse_mode=parse_mode,
                reply_markup=reply_markup)
            return True
        except Exception as exc:
            logger.error("could not replace payment photo message: %s", exc)
            return False
    return await _safe_edit_callback_message(
        q, text, parse_mode=parse_mode, reply_markup=reply_markup)


async def _generate_number_callback_impl(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if not await _require_access(update, context, edit_target=q.message):
        return
    uid = q.from_user.id
    chat_id = q.message.chat_id
    sess = await _ensure_session(uid)
    if q.data in ("change_number", "generate_number"):
        _cancel_user_otp_check(uid)

    # Selecting a device only opens its details. OTPs are fetched when the
    # User taps CHECK OTP to perform a one-time Firebase fetch.
    if q.data == "change_number":
        # CHANGE NUMBER selects another cached number and opens its details
        # directly; it no longer sends the user back to the list.
        candidates = dict(sess.get("devices") or {})
        current = sess.get("current_device")
        choices = [(device_id, info) for device_id, info in candidates.items()
                   if device_id != current]
        if choices:
            new_device_id, new_info = random.choice(choices)
            sess["current_device"] = new_device_id
            await _show_device_view(q, sess, new_device_id)
            return

    if not global_fb_list:
        await _safe_edit_callback_message(
            q,
            "⚠️ *No numbers available right now.*\n\n"
            "Admin ne abhi koi Firebase add nahi kiya.\n"
            "Thodi der baad try karo.",
            parse_mode="Markdown", reply_markup=connect_inline_kb())
        return

    devices = dict(global_device_cache.get("devices") or {})
    sess["fb_list"] = list(global_fb_list)

    if not devices:
        await _safe_edit_callback_message(
            q,
            "⚠️ *Abhi ready online number nahi hai.*\n\n"
            "Admin device snapshot background me refresh ho raha hai.",
            parse_mode="Markdown", reply_markup=connect_inline_kb())
        return

    # Use the same complete, cached recent-OTP inventory as the
    # Firebase admin panel; do not truncate the candidate list before filtering.
    eligible_ids = global_device_cache.get("recent_otp_device_ids")
    if (eligible_ids is None or
            global_device_cache.get("recent_otp_hours") != RECENT_OTP_HOURS):
        eligible_devices = await _filter_devices_with_recent_otp(
            devices, hours=RECENT_OTP_HOURS)
        global_device_cache["recent_otp_device_ids"] = sorted(eligible_devices)
        global_device_cache["recent_otp_hours"] = RECENT_OTP_HOURS
        _save_global_device_cache(global_device_cache)
    devices = _cached_recent_otp_devices()
    if not devices:
        await _safe_edit_callback_message(
            q,
            f"📭 *No number with a recent OTP in the last {RECENT_OTP_HOURS} hours.*\n\n"
            "Thodi der baad dobara GET NUMBER try karo.",
            parse_mode="Markdown", reply_markup=connect_inline_kb(uid))
        return

    # Get Number opens the complete recent-OTP filtered list. Each number is an
    # inline button; tapping it opens the existing device-detail/OTP screen.
    sess["devices"] = devices
    sess["current_device"] = ""
    sess["mode"] = "online"
    sess["device_page"] = 0
    sess["online_count"] = len(devices)
    sess["offline_count"] = int(global_device_cache.get("offline_count", 0) or 0)
    sess["total_count"] = sess["online_count"] + sess["offline_count"]
    await _show_cached_device_list(q, sess)
    return

def _button_loading_status(callback_data: str) -> str:
    """Native callback toast text, matching main.py's loading behavior."""
    data = str(callback_data or "")
    if data == "generate_number":
        return "📱 Loading Numbers..."
    if data == "change_number":
        return "🔄 Changing Number..."
    if data.startswith("admin_"):
        return "⚙️ Loading Admin Panel..."
    if data == "profile":
        return "👤 Loading Profile..."
    if data in {"refer_earn", "copy_ref_link", "share_ref_link"}:
        return "👥 Loading Refer & Earn..."
    if data in {"device_list", "scan_active"} or data.startswith(("dev:", "devpage:")):
        return "📱 Loading Numbers..."
    if data.startswith("sms"):
        return "📩 Loading OTPs..."
    if data.startswith(("payment_", "buy_access")):
        return "💳 Loading Payment..."
    if data in {"main_menu", "menu_back"}:
        return "🏠 Loading Menu..."
    if data.startswith(("scan_fb:", "fbnoop:")):
        return "🔍 Checking Firebase..."
    return "⏳ Loading..."


_ANSWERED_CALLBACK_IDS = set()
_BUTTON_LOCKS: Dict[int, asyncio.Lock] = {}
_START_LOCKS: Dict[int, asyncio.Lock] = {}
_LAST_START_HANDLED: Dict[int, float] = {}
_START_DEBOUNCE_SECONDS = 3.0


async def _answer_callback_once(query, *args, **kwargs):
    """Acknowledge a callback at most once, including handler-level alerts.

    Telegram expires callback queries after ~30 seconds. When the bot is busy
    the update may arrive after that window; answering then raises BadRequest.
    Treat that as a normal timeout instead of an error.
    """
    query_id = query.id
    if query_id in _ANSWERED_CALLBACK_IDS:
        return None
    _ANSWERED_CALLBACK_IDS.add(query_id)
    try:
        return await query.answer(*args, **kwargs)
    except BadRequest as exc:
        msg = str(exc).lower()
        if "query is too old" in msg or "query id is invalid" in msg:
            logger.debug("ignored expired callback query id=%s", query_id)
            return None
        _ANSWERED_CALLBACK_IDS.discard(query_id)
        raise
    except Exception:
        _ANSWERED_CALLBACK_IDS.discard(query_id)
        raise


async def _run_button_with_indicator(update: Update, context: ContextTypes.DEFAULT_TYPE,
                                     callback):
    """Run a callback with immediate feedback and one native Telegram answer.

    PTB processes updates concurrently, so rapid taps from the same user can
    otherwise edit/delete the same message at the same time.  Serialize only
    that user's callbacks briefly; different users stay fully concurrent.
    If the same user taps again while a slow action (e.g. a Firebase scan)
    is still running, the new tap waits at most ~8s and then runs anyway
    instead of freezing behind the old one — with hundreds of users this
    keeps every button responsive and balanced.
    """
    query = update.callback_query
    user_id = query.from_user.id
    lock = _BUTTON_LOCKS.setdefault(user_id, asyncio.Lock())
    try:
        await _answer_callback_once(
            query, _button_loading_status(query.data), show_alert=False)
        acquired = False
        try:
            await asyncio.wait_for(lock.acquire(), timeout=8)
            acquired = True
        except asyncio.TimeoutError:
            logger.debug("button lock timeout user=%s data=%s; running unlocked",
                         user_id, query.data)
        try:
            await callback(update, context)
        finally:
            if acquired:
                lock.release()
    finally:
        _ANSWERED_CALLBACK_IDS.discard(query.id)


async def generate_number_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await _run_button_with_indicator(
        update, context, _generate_number_callback_impl)


# ============================================================
# ADMIN COMMAND
# ============================================================
async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in ADMIN_IDS:
        await update.message.reply_text("⛔ Admin only.")
        return
    _stop_admin_panel_live_task(uid)
    await update.message.reply_text(
        "🛠 *Admin Panel*\n\nSelect an action:",
        parse_mode="Markdown", reply_markup=admin_panel_kb())


# ============================================================
# ADMIN TEXT INPUT
# ============================================================
async def admin_text_input(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global global_fb_list
    uid = update.effective_user.id
    action = context.user_data.get("admin_action")
    if uid not in ADMIN_IDS or not action:
        payment_action = context.user_data.get("payment_admin_action")
        if uid not in ADMIN_IDS or not payment_action:
            return
    text = (update.message.text or "").strip()

    payment_action = context.user_data.get("payment_admin_action")
    if payment_action:
        if payment_action == "upi":
            account = _default_upi_account()
            if account.get("id"):
                account["upi_id"] = text
            elif text:
                PAYMENT_CONFIG["upi_accounts"] = [{
                    "id": "upi_default", "upi_id": text,
                    "qr_file_id": PAYMENT_CONFIG.get("upi_qr_file_id", ""),
                    "is_default": True,
                }]
            PAYMENT_CONFIG["upi_enabled"] = bool(text)
            _sync_default_upi_legacy_fields()
            context.user_data.pop("payment_admin_action", None)
            _save_payment_config()
            await update.message.reply_text("✅ UPI ID updated.", reply_markup=admin_panel_kb())
            return
        if payment_action == "upi_add_id":
            if not text or "@" not in text:
                await update.message.reply_text("❌ Valid UPI ID भेजो। Example: name@upi")
                return
            context.user_data["payment_new_upi_id"] = text
            context.user_data["payment_admin_action"] = "upi_add_qr"
            await update.message.reply_text(
                "📸 अब इसी UPI payment का QR photo भेजो।\n"
                "QR न हो तो भी कोई photo भेजकर account save कर सकते हो।")
            return
        if payment_action == "usdt_wallet":
            PAYMENT_CONFIG["usdt_wallet"] = text
            PAYMENT_CONFIG["usdt_enabled"] = bool(text)
            context.user_data.pop("payment_admin_action", None)
            _save_payment_config()
            await update.message.reply_text("✅ USDT wallet updated.", reply_markup=admin_panel_kb())
            return
        if payment_action == "usdt_wallet_network":
            net = context.user_data.pop("payment_network", "trc20")
            cfg = PAYMENT_CONFIG.setdefault("usdt_networks", {}).setdefault(net, {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []})
            cfg["wallet"] = text
            cfg["enabled"] = bool(text)
            context.user_data.pop("payment_admin_action", None)
            _save_payment_config()
            await update.message.reply_text(f"✅ {net.upper()} wallet updated.", reply_markup=admin_panel_kb())
            return
        if payment_action == "plan_edit_price":
            try:
                price = float(text)
                if not (0 < price < float("inf")):
                    raise ValueError
            except ValueError:
                await update.message.reply_text("❌ Positive price भेजें, जैसे <code>499</code>.", parse_mode="HTML")
                return
            edit = context.user_data.pop("payment_plan_edit", {})
            method = edit.get("method", "inr")
            network = edit.get("network", "")
            plan_id = str(edit.get("plan_id", ""))
            plans = (PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {}).get("plans", [])
                     if method == "usdt" and network else PAYMENT_CONFIG.get("inr_plans", []))
            plan = next((item for item in plans if str(item.get("id")) == plan_id), None)
            if not plan:
                context.user_data.pop("payment_admin_action", None)
                await update.message.reply_text("❌ Plan नहीं मिला; सूची फिर खोलें।")
                return
            plan["price"] = int(price) if price.is_integer() else price
            context.user_data.pop("payment_admin_action", None)
            _save_payment_config()
            await update.message.reply_text("✅ Plan price updated.", reply_markup=admin_panel_kb())
            return
        if payment_action == "plan_hours":
            try:
                hours = float(text)
                if hours <= 0:
                    raise ValueError
            except ValueError:
                await update.message.reply_text("❌ Valid positive hours भेजो। Example: 24")
                return
            context.user_data["payment_plan_hours"] = hours
            context.user_data["payment_admin_action"] = "plan_prices"
            await update.message.reply_text(
                f"अब {'INR' if context.user_data.get('payment_plan_method') == 'inr' else 'USDT'} price भेजो।\n"
                "Example: <code>30</code>",
                parse_mode="HTML")
            return
        if payment_action == "plan_prices":
            try:
                price = float(text)
                hours = float(context.user_data.pop("payment_plan_hours"))
                method = context.user_data.pop("payment_plan_method", "inr")
                if price <= 0:
                    raise ValueError
            except (ValueError, TypeError):
                await update.message.reply_text("❌ Valid positive price भेजो।")
                return
            plan_id = ("inr" if method == "inr" else "usd") + "".join(random.choices("0123456789", k=6))
            new_plan = {
                "id": plan_id, "hours": hours,
                "price": price if price % 1 else int(price),
            }
            if method == "usdt" and context.user_data.get("payment_plan_network"):
                net = context.user_data.pop("payment_plan_network")
                PAYMENT_CONFIG.setdefault("usdt_networks", {}).setdefault(net, {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []}).setdefault("plans", []).append(new_plan)
            else:
                PAYMENT_CONFIG.setdefault("inr_plans" if method == "inr" else "usdt_plans", []).append(new_plan)
            context.user_data.pop("payment_admin_action", None)
            _save_payment_config()
            await update.message.reply_text("✅ Payment plan added.", reply_markup=admin_panel_kb())
            return

    if action == "referral_reward":
        try:
            hours = float(text)
            if hours <= 0 or hours != hours or hours in (float("inf"), float("-inf")):
                raise ValueError
        except (ValueError, TypeError):
            await update.message.reply_text(
                "❌ Reward positive number होना चाहिए। Example: 1 या 3",
                reply_markup=admin_panel_kb())
            return
        set_referral_hours(hours)
        context.user_data.pop("admin_action", None)
        await update.message.reply_text(
            f"✅ <b>Referral Reward Updated</b>\n\n"
            f"अब हर successful referral पर <b>{html_escape(format_referral_reward(hours))}</b> access मिलेगा।",
            parse_mode="HTML", reply_markup=admin_panel_kb())
        return

    if action == "user_detail":
        context.user_data.pop("admin_action", None)
        target_text = re.sub(r"\D", "", text)
        if not target_text:
            await update.message.reply_text(
                "❌ सही User ID भेजें (केवल number)।", reply_markup=admin_panel_kb())
            return
        try:
            target_uid = int(target_text)
        except ValueError:
            await update.message.reply_text(
                "❌ Valid User ID भेजो।", reply_markup=admin_panel_kb())
            return
        await _refresh_shared_user_record(target_uid)
        rec = _ensure_user_record(target_uid)
        name = "User"
        try:
            chat = await context.bot.get_chat(target_uid)
            name = chat.full_name or chat.first_name or "User"
        except Exception:
            pass
        access = "Active" if has_access(target_uid) else "Inactive"
        time_left = format_remaining_time(target_uid)
        refs = int(rec.get("referral_count", 0) or 0)
        banned = "Yes" if rec.get("banned") else "No"
        detail = (
            f"🆔 User ID: <code>{target_uid}</code>\n"
            f"👋 Name: <b>{html_escape(name)}</b>\n"
            f"🔐 Access: <b>{access}</b>\n"
            f"⌛ Time left: <b>{html_escape(time_left)}</b>\n"
            f"🎁 Successful referrals: <b>{refs}</b>\n"
            f"🚫 Banned: <b>{banned}</b>"
        )
        await update.message.reply_text(
            detail, parse_mode="HTML", reply_markup=admin_panel_kb())
        return

    if action == "adjust_time":
        parts = text.split()
        if len(parts) != 2:
            await update.message.reply_text(
                "❌ Format: `<user_id> <hours>`\nExample: `123456789 24` या `123456789 -6`",
                parse_mode="Markdown", reply_markup=admin_panel_kb())
            return
        try:
            target_uid = int(parts[0])
            hours = float(parts[1])
            if target_uid <= 0 or not (hours == hours) or hours in (float("inf"), float("-inf")):
                raise ValueError
        except (ValueError, TypeError):
            await update.message.reply_text(
                "❌ User ID और hours valid number होने चाहिए।",
                reply_markup=admin_panel_kb())
            return
        context.user_data.pop("admin_action", None)
        await _refresh_shared_user_record(target_uid)
        adjust_access_time(target_uid, int(hours * 3600))
        remaining = format_remaining_time(target_uid)
        action_text = "Added" if hours >= 0 else "Reduced"
        await update.message.reply_text(
            f"✅ <b>Access Time {action_text}</b>\n\n"
            f"👤 User: <code>{target_uid}</code>\n"
            f"⏱ Change: <b>{hours:+g} hours</b>\n"
            f"📊 New Access: <b>{html_escape(remaining)}</b>",
            parse_mode="HTML", reply_markup=admin_panel_kb())
        try:
            await context.bot.send_message(
                target_uid,
                "🎁 <b>ACCESS TIME UPDATED</b>\n\n"
                f"Admin ने आपका access <b>{hours:+g} hours</b> बदला है।\n"
                f"📊 नया access: <b>{html_escape(remaining)}</b>",
                parse_mode="HTML")
        except Exception as exc:
            logger.info("access-time notify failed for %s: %s", target_uid, exc)
        return

    if action == "ban_user":
        context.user_data.pop("admin_action", None)
        target_text = re.sub(r"\D", "", text)
        if not target_text:
            await update.message.reply_text(
                "❌ सही User ID भेजें (केवल number)।", reply_markup=admin_panel_kb())
            return
        target_uid = int(target_text)
        rec = _ensure_user_record(target_uid)
        status = "🔴 BANNED" if rec.get("banned", False) else "🟢 ACTIVE"
        await update.message.reply_text(
            "👤 <b>User Found</b>\n\n"
            f"🆔 ID: <code>{target_uid}</code>\n"
            f"📊 Status: <b>{status}</b>\n\n"
            "नीचे BAN या UNBAN दबाएँ:",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [styled_button("🚫 BAN", f"admin_apply_ban:{target_uid}:ban", "danger")],
                [styled_button("✅ UNBAN", f"admin_apply_ban:{target_uid}:unban", "success")],
                [styled_button("🔄 और Ban/Unban", "admin_ban_user", "primary"),
                 styled_button("🔙 ADMIN PANEL", "admin_back", "danger")],
            ]))
        return

    # ---------- GIFT SINGLE: expects "<user_id> <hours>" ----------
    if action == "gift_single":
        parts = text.split()
        if len(parts) != 2:
            await update.message.reply_text(
                "❌ Format: `<user_id> <hours>`\n"
                "Example: `123456789 5`",
                parse_mode="Markdown", reply_markup=admin_gift_kb())
            return
        try:
            target_uid = int(parts[0].strip())
            hours = float(parts[1].strip())
        except (ValueError, TypeError):
            await update.message.reply_text(
                "❌ Invalid user ID or hours. Example: `123456789 5`",
                parse_mode="Markdown", reply_markup=admin_gift_kb())
            return
        if hours <= 0 or hours > GIFT_ACCESS_MAX_HOURS:
            await update.message.reply_text(
                f"❌ Hours 1 se {GIFT_ACCESS_MAX_HOURS} ke beech hone chahiye.",
                reply_markup=admin_gift_kb())
            return
        seconds = int(hours * 3600)
        await _refresh_shared_user_record(target_uid)
        _ensure_user_record(target_uid)
        grant_access(target_uid, seconds)
        context.user_data.pop("admin_action", None)
        remaining = format_remaining_time(target_uid)
        # Notify user
        notified = False
        try:
            await context.bot.send_message(
                chat_id=target_uid,
                text=_bold_blockquote(
                    "🎁 𝗔𝗖𝗖𝗘𝗦𝗦 𝗚𝗜𝗙𝗧𝗘𝗗\n\n"
                    f"⏳ 𝗚𝗶𝗳𝘁𝗲𝗱 𝗧𝗶𝗺𝗲 : {hours:g} 𝗛𝗼𝘂𝗿𝘀\n"
                    f"📊 𝗡𝗲𝘄 𝗔𝗰𝗰𝗲𝘀𝘀 : {remaining}\n\n"
                    "✅ 𝗬𝗼𝘂 𝗰𝗮𝗻 𝗻𝗼𝘄 𝘂𝘀𝗲 𝘁𝗵𝗲 𝗯𝗼𝘁."),
                parse_mode="HTML")
            notified = True
        except Exception as exc:
            logger.info("gift notify failed for %s: %s", target_uid, exc)
        await update.message.reply_text(
            f"✅ *Access Gifted*\n\n"
            f"👤 User: `{target_uid}`\n"
            f"⏳ Hours: `{hours:g}`\n"
            f"📊 New Access: `{remaining}`\n"
            f"📨 Notified: `{'Yes' if notified else 'No'}`",
            parse_mode="Markdown", reply_markup=admin_panel_kb())
        return

    # ---------- GIFT ALL: expects "<hours>" ----------
    if action == "gift_all":
        try:
            hours = float(text.strip())
        except (ValueError, TypeError):
            await update.message.reply_text(
                "❌ Invalid hours. Example: `5`",
                parse_mode="Markdown", reply_markup=admin_gift_kb())
            return
        if hours <= 0 or hours > GIFT_ACCESS_MAX_HOURS:
            await update.message.reply_text(
                f"❌ Hours 1 se {GIFT_ACCESS_MAX_HOURS} ke beech hone chahiye.",
                reply_markup=admin_gift_kb())
            return
        seconds = int(hours * 3600)
        context.user_data.pop("admin_action", None)
        sent = failed = 0
        # Preload canonical users once so existing expiries are extended, not reset.
        shared_profiles = await _shared_request("GET", "users")
        if not isinstance(shared_profiles, dict):
            await update.message.reply_text(
                "❌ Shared user database is unavailable; no bulk access changes were made.",
                reply_markup=admin_gift_kb())
            return
        if isinstance(shared_profiles, dict):
            for shared_uid, shared_rec in shared_profiles.items():
                try:
                    _apply_shared_user_record(int(shared_uid), shared_rec)
                except (TypeError, ValueError):
                    continue
            known_users.update(SHARED_USER_IDS)
            _save_user_ids()
        for target_uid in list(known_users):
            if not isinstance(shared_profiles, dict):
                await _refresh_shared_user_record(target_uid)
            _ensure_user_record(target_uid)
            grant_access(target_uid, seconds, persist=False)
            remaining = format_remaining_time(target_uid)
            try:
                await context.bot.send_message(
                    chat_id=target_uid,
                    text=_bold_blockquote(
                        "🎁 𝗔𝗖𝗖𝗘𝗦𝗦 𝗚𝗜𝗙𝗧𝗘𝗗\n\n"
                        f"⏳ 𝗚𝗶𝗳𝘁𝗲𝗱 𝗧𝗶𝗺𝗲 : {hours:g} 𝗛𝗼𝘂𝗿𝘀\n"
                        f"📊 𝗡𝗲𝘄 𝗔𝗰𝗰𝗲𝘀𝘀 : {remaining}\n\n"
                        "✅ 𝗬𝗼𝘂 𝗰𝗮𝗻 𝗻𝗼𝘄 𝘂𝘀𝗲 𝘁𝗵𝗲 𝗯𝗼𝘁."),
                    parse_mode="HTML")
                sent += 1
            except Exception as exc:
                failed += 1
                logger.info("gift-all notify failed for %s: %s", target_uid, exc)
        _save_referral_db()
        await update.message.reply_text(
            f"🎁 *Gift All Complete*\n\n"
            f"⏳ Hours: `{hours:g}`\n"
            f"👥 Total Users: `{len(known_users)}`\n"
            f"✅ Notified: `{sent}`\n"
            f"❌ Failed: `{failed}`",
            parse_mode="Markdown", reply_markup=admin_panel_kb())
        return

    # ---------- BULK ADD FIREBASE (validate each URL before saving) ----------
    if action == "bulk_add_firebase":
        context.user_data.pop("admin_action", None)
        raw_items = [item.strip() for item in re.split(r"[\s,;]+", text) if item.strip()]
        if not raw_items:
            await update.message.reply_text(
                "❌ Koi URL nahi mila. Har Firebase URL alag line mein bhejein.",
                reply_markup=admin_firebases_kb())
            return

        added = []
        invalid = []
        duplicates = []
        limit_skipped = []
        seen_in_message = set()
        existing_urls = {url.rstrip("/") for url, _ in global_fb_list}
        wait_msg = await update.message.reply_text(
            f"⏳ {len(raw_items)} Firebase URL(s) validate ho rahe hain...")

        for raw_item in raw_items:
            url = normalize_fb_url(raw_item)
            if not url:
                invalid.append(raw_item[:80])
                continue
            if url in existing_urls or url in seen_in_message:
                duplicates.append(url)
                continue
            if len(global_fb_list) >= MAX_FIREBASES:
                limit_skipped.append(url)
                continue
            seen_in_message.add(url)
            session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
            try:
                clients, _ = await _try_fetch_clients(session, url)
                if not clients:
                    invalid.append(url)
                    continue
            except Exception as exc:
                logger.warning("bulk Firebase validation failed [%s]: %s",
                               fb_host_short(url), exc)
                invalid.append(url)
                continue
            finally:
                await session.close()

            tag = f"FB{len(global_fb_list) + 1}"
            _DELETED_FIREBASE_URLS.discard(url)
            global_fb_list.append((url, tag))
            existing_urls.add(url)
            added.append((url, tag, len(clients)))

        if added:
            _save_global_firebases()
            _retag_global_firebases()
            # Refresh once after the batch so new databases are included by
            # the same cache/validity pipeline used for existing Firebases.
            await refresh_global_device_cache()
            _last_refresh_time = time.monotonic()

        try:
            await wait_msg.delete()
        except Exception:
            pass

        lines = [
            "📦 *Bulk Firebase — Result*",
            "",
            f"✅ Added and validated: `{len(added)}`",
            f"⚠️ Duplicate: `{len(duplicates)}`",
            f"❌ Invalid/unreachable/empty: `{len(invalid)}`",
            f"⛔ Skipped (max {MAX_FIREBASES}): `{len(limit_skipped)}`",
            f"📊 Total: `{len(global_fb_list)}/{MAX_FIREBASES}`",
        ]
        if added:
            lines.extend(["", "*Added databases:*"])
            for index, (url, _old_tag, client_count) in enumerate(added, 1):
                tag = f"FB{len(global_fb_list) - len(added) + index}"
                lines.append(f"• `{tag}` — `{fb_host_short(url)}` ({client_count} clients)")
        if invalid:
            lines.extend(["", "*Invalid/unreachable URLs (up to 5):*"])
            lines.extend(f"• `{url[:70]}`" for url in invalid[:5])
        await update.message.reply_text(
            "\n".join(lines), parse_mode="Markdown",
            reply_markup=admin_firebases_kb())
        return

    # ---------- ADD FIREBASE ----------
    if action == "add_firebase":
        url = normalize_fb_url(text)
        if not url:
            await update.message.reply_text("❌ Invalid Firebase URL.")
            return
        if any(u == url for u, _ in global_fb_list):
            await update.message.reply_text("⚠️ Already added.", reply_markup=admin_panel_kb())
            context.user_data.pop("admin_action", None)
            return
        if len(global_fb_list) >= MAX_FIREBASES:
            await update.message.reply_text(f"❌ Max {MAX_FIREBASES}.",
                                            reply_markup=admin_panel_kb())
            context.user_data.pop("admin_action", None)
            return
        msg = await update.message.reply_text("⏳ Validating Firebase...")
        session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
        try:
            try:
                clients, _ = await _try_fetch_clients(session, url)
                ok = bool(clients)
            except Exception as exc:
                logger.warning("Firebase validation failed [%s]: %s",
                               fb_host_short(url), type(exc).__name__)
                clients, ok = {}, False
        finally:
            await session.close()
        if not ok:
            await msg.edit_text(
                "❌ Firebase validate नहीं हुआ।\n\n"
                "URL check करें और सुनिश्चित करें कि यह Realtime Database root URL है "
                "और bot को read access मिलता है।",
                reply_markup=admin_back_kb())
            return
        new_tag = f"FB{len(global_fb_list) + 1}"
        _DELETED_FIREBASE_URLS.discard(url)
        global_fb_list.append((url, new_tag))
        if not _save_global_firebases():
            global_fb_list.pop()
            await msg.edit_text(
                "❌ Firebase validate हो गया, लेकिन config file में save नहीं हो पाया।\n\n"
                f"Config path: `{GLOBAL_FB_FILE}`\n"
                "Runtime folder में write permission और file path check करें।",
                parse_mode="Markdown", reply_markup=admin_back_kb())
            return
        context.user_data.pop("admin_action", None)
        await refresh_global_device_cache()
        online = offline = 0
        try:
            online, offline = await fetch_counts_from_one(url, new_tag)
        except Exception:
            pass
        await msg.edit_text(
            f"✅ *Firebase Added*\n\n🔗 `{new_tag}`\n"
            f"🟢 Online: `{online}`\n🔴 Offline: `{offline}`\n"
            f"📊 Panels: {len(global_fb_list)}/{MAX_FIREBASES}",
            parse_mode="Markdown", reply_markup=admin_panel_kb())
        return

    # ---------- ADD CHANNEL ----------
    if action == "add_channel":
        username = text
        if username.startswith("https://t.me/"):
            username = "@" + username.rstrip("/").rsplit("/", 1)[-1].split("?", 1)[0]
        if not re.fullmatch(r"@[A-Za-z0-9_]{5,32}", username):
            await update.message.reply_text(
                "❌ Valid public channel username bhejein, example: @mychannel")
            return
        if any(str(c.get("id")).lower() == username.lower() for c in REQUIRED_CHANNELS):
            await update.message.reply_text("⚠️ Yeh channel already added hai.",
                                            reply_markup=admin_panel_kb())
            context.user_data.pop("admin_action", None)
            return
        try:
            chat = await context.bot.get_chat(username)
            title = chat.title or username
        except Exception as exc:
            logger.warning("admin channel validation failed: %s", exc)
            await update.message.reply_text(
                "❌ Channel nahi mila ya bot ko access nahi hai.")
            return
        REQUIRED_CHANNELS.append({
            "id": username,
            "label": title,
            "url": f"https://t.me/{username.lstrip('@')}",
        })
        _save_required_channels()
        context.user_data.pop("admin_action", None)
        await update.message.reply_text(
            f"✅ Force-join channel added: *{title}*",
            parse_mode="Markdown", reply_markup=admin_panel_kb())
        return

    # ---------- BROADCAST ----------
    if action == "broadcast":
        context.user_data.pop("admin_action", None)
        sent = failed = 0
        for target_uid in list(known_users):
            try:
                await context.bot.send_message(chat_id=target_uid, text=text)
                sent += 1
            except Exception as exc:
                failed += 1
                logger.info("broadcast failed for %s: %s", target_uid, exc)
        await update.message.reply_text(
            f"📢 Broadcast complete.\n\n✅ Sent: {sent}\n❌ Failed: {failed}",
            reply_markup=admin_panel_kb())


async def _handle_user_add_firebase(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle a normal (non-admin) user pasting a Firebase URL after ADD FIREBASE."""
    uid = update.effective_user.id
    sess = await _ensure_session(uid)
    sess["awaiting_fb_add"] = False
    context.user_data.pop("awaiting_url", None)
    text = (update.effective_message.text or "").strip() if update.effective_message else ""
    if len(sess.get("fb_list", [])) >= MAX_FIREBASES:
        await update.effective_message.reply_text(
            f"❌ Maximum {MAX_FIREBASES} Firebase allowed.", reply_markup=manage_fb_kb(uid))
        return
    url = normalize_fb_url(text)
    if not url:
        await update.effective_message.reply_text(
            "❌ Invalid Firebase URL. Sahi URL dobara bhejein ya /start karein.",
            reply_markup=manage_fb_kb(uid))
        return
    if url.rstrip("/") in {u.rstrip("/") for u, _ in sess.get("fb_list", [])}:
        await update.effective_message.reply_text(
            "⚠️ Ye Firebase pehle se added hai.", reply_markup=manage_fb_kb(uid))
        return
    wait_msg = await update.effective_message.reply_text("⏳ Firebase validate ho raha hai...")
    session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
    try:
        clients, _ = await _try_fetch_clients(session, url)
    except Exception as exc:
        logger.warning("user add-firebase validation failed: %s", exc)
        clients = None
    finally:
        await session.close()
    try:
        await wait_msg.delete()
    except Exception:
        pass
    if not clients:
        await update.effective_message.reply_text(
            "❌ Firebase unreachable ya invalid hai. URL check karke dobara try karein.",
            reply_markup=manage_fb_kb(uid))
        return
    tag = f"FB{len(sess.get('fb_list', [])) + 1}"
    sess.setdefault("fb_list", []).append((url, tag))
    await update.effective_message.reply_text(
        f"✅ Firebase added: `{tag}` ({len(clients)} clients)",
        parse_mode="Markdown", reply_markup=manage_fb_kb(uid))


async def text_router(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Route admin text through the same per-user lock as button callbacks.

    Add-Firebase URLs and payment settings update context.user_data; without
    this lock a fast button tap could race that state and make the input look
    randomly ignored.
    """
    _sess = user_sessions.get(update.effective_user.id, {})
    # Handle number search
    if _sess.get("awaiting_search"):
        query = (update.message.text or "").strip()
        digits = re.sub(r"\D", "", query)
        if len(digits) != 10:
            await update.message.reply_text(
                "❌ Sirf 10-digit number bhejo.",
                reply_markup=InlineKeyboardMarkup([
                    [styled_button("🔙 BACK", "device_list", "danger")]
                ]))
            return
        _sess["awaiting_search"] = False
        devices = _sess.get("devices", {})
        found = None
        for cid, info in devices.items():
            phone = str(info.get("phone") or "").strip()
            if phone == digits or phone.endswith(digits):
                found = (cid, info)
                break
        if found:
            cid, info = found
            phone = info.get("phone", digits)
            await update.message.reply_text(
                f"✅ *FOUND* · {phone}\n\n"
                f"Number mil gaya.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [styled_button("✅ OPEN NUMBER", f"dev:{cid}", "success")],
                    [styled_button("🔙 ONLINE LIST", "scan_active", "primary")],
                ]))
        else:
            await update.message.reply_text(
                "❌ Koi number match nahi hua.\n\n"
                "Offline numbers bhi search hote hain.",
                reply_markup=InlineKeyboardMarkup([
                    [styled_button("🔙 BACK", "device_list", "danger")]
                ]))
        return
    if context.user_data.get("awaiting_url") or _sess.get("awaiting_fb_add"):
        user_id = update.effective_user.id
        lock = _BUTTON_LOCKS.setdefault(user_id, asyncio.Lock())
        async with lock:
            await _handle_user_add_firebase(update, context)
        return
    if not (context.user_data.get("payment_admin_action")
            or context.user_data.get("admin_action")):
        return
    user_id = update.effective_user.id
    lock = _BUTTON_LOCKS.setdefault(user_id, asyncio.Lock())
    async with lock:
        await admin_text_input(update, context)


async def payment_screenshot_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    admin_action = context.user_data.get("payment_admin_action")
    if admin_action == "usdt_qr_network" and update.message and update.message.photo:
        if update.effective_user.id not in ADMIN_IDS:
            return
        net = context.user_data.pop("payment_network", "trc20")
        cfg = PAYMENT_CONFIG.setdefault("usdt_networks", {}).setdefault(net, {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []})
        cfg["qr_file_id"] = update.message.photo[-1].file_id
        context.user_data.pop("payment_admin_action", None)
        _save_payment_config()
        await update.message.reply_text(f"✅ {net.upper()} QR updated.", reply_markup=admin_panel_kb())
        return
    if admin_action == "upi_add_qr" and update.message and update.message.photo:
        if update.effective_user.id not in ADMIN_IDS:
            return
        upi_id = context.user_data.pop("payment_new_upi_id", "").strip()
        if not upi_id:
            context.user_data.pop("payment_admin_action", None)
            await update.message.reply_text("❌ UPI ID missing. फिर से ADD UPI करें।")
            return
        accounts = PAYMENT_CONFIG.setdefault("upi_accounts", [])
        account = {
            "id": "upi_" + "".join(random.choices("0123456789", k=8)),
            "upi_id": upi_id,
            "qr_file_id": update.message.photo[-1].file_id,
            "is_default": not bool(accounts),
        }
        accounts.append(account)
        if len(accounts) == 1:
            PAYMENT_CONFIG["upi_enabled"] = True
        context.user_data.pop("payment_admin_action", None)
        _sync_default_upi_legacy_fields()
        _save_payment_config()
        await update.message.reply_text("✅ UPI payment added.", reply_markup=admin_panel_kb())
        return
    if admin_action in ("upi_qr", "usdt_qr") and update.message and update.message.photo:
        if update.effective_user.id not in ADMIN_IDS:
            return
        key = "upi_qr_file_id" if admin_action == "upi_qr" else "usdt_qr_file_id"
        PAYMENT_CONFIG[key] = update.message.photo[-1].file_id
        if admin_action == "upi_qr":
            account = _default_upi_account()
            if account.get("id"):
                account["qr_file_id"] = update.message.photo[-1].file_id
        context.user_data.pop("payment_admin_action", None)
        _sync_default_upi_legacy_fields()
        _save_payment_config()
        await update.message.reply_text(
            f"✅ {'UPI' if key.startswith('upi') else 'USDT'} QR save हो गया।",
            reply_markup=admin_panel_kb())
        return
    selection = context.user_data.get("awaiting_payment_screenshot")
    if not selection or not update.message or not update.message.photo:
        return
    context.user_data.pop("awaiting_payment_screenshot", None)
    method = selection.get("method", "upi")
    plan_key = "usdt_plans" if method == "usdt" else "inr_plans"
    network = selection.get("network", "")
    plan_list = (PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {}).get("plans", [])
                 if method == "usdt" and network else PAYMENT_CONFIG.get(plan_key, []))
    plan = next((p for p in plan_list
                 if str(p.get("id")) == str(selection.get("plan_id"))), None)
    if not plan:
        await update.message.reply_text("❌ Plan unavailable. /start से दोबारा try करो।")
        return
    amount = plan.get("price", 0)
    currency = "USDT" if method == "usdt" else "₹"
    pay_id = "PAY-" + "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=8))
    while pay_id in PAYMENT_CONFIG.setdefault("pending_payments", {}):
        pay_id = "PAY-" + "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", k=8))
    payment = {
        "user_id": update.effective_user.id,
        "user_name": update.effective_user.full_name or "User",
        "plan_id": plan.get("id"),
        "hours": plan.get("hours", 0),
        "duration": _plan_duration(plan.get("hours", 0)),
        "amount": f"{currency}{amount}",
        "method": method.upper(),
        "network": network,
        "screenshot_file_id": update.message.photo[-1].file_id,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "status": "pending",
    }
    PAYMENT_CONFIG["pending_payments"][pay_id] = payment
    _save_payment_config()
    await update.message.reply_text(
        f"📸 <b>Payment screenshot received</b>\n\n"
        f"🆔 ID: <code>{pay_id}</code>\n"
        f"📦 Plan: <b>{payment['duration']}</b>\n"
        f"💰 Amount: <b>{payment['amount']}</b>\n\n"
        "⏳ Admin approval का इंतज़ार है। Approval के बाद access तुरंत activate होगा।",
        parse_mode="HTML")
    admin_caption = (
        f"💰 <b>NEW PAYMENT REQUEST</b>\n\n"
        f"🆔 Payment: <code>{pay_id}</code>\n"
        f"👤 User: <code>{payment['user_id']}</code>\n"
        f"📦 Plan: <b>{payment['duration']}</b>\n"
        f"💵 Amount: <b>{payment['amount']}</b>\n"
        f"💳 Method: <b>{payment['method']}</b>\n"
        f"🕒 {payment['created_at']}"
    )
    markup = InlineKeyboardMarkup([[
        styled_button("✅ APPROVE", f"admin_payment_approve:{pay_id}", "success"),
        styled_button("❌ REJECT", f"admin_payment_reject:{pay_id}", "danger"),
    ]])
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_photo(admin_id, photo=payment["screenshot_file_id"],
                                         caption=admin_caption, parse_mode="HTML",
                                         reply_markup=markup)
        except Exception as exc:
            logger.warning("payment admin notification failed: %s", exc)


def _parse_prefixed(device_id: str):
    if "|" in device_id:
        parts = device_id.split("|", 1)
        return parts[0], parts[1]
    return "", device_id


def _find_fb_url_by_tag(uid: int, tag: str) -> Optional[str]:
    for url, t in global_fb_list:
        if t == tag:
            return url
    sess = user_sessions.get(uid)
    if sess:
        for url, t in sess.get("fb_list", []):
            if t == tag:
                return url
    return None


# ============================================================
# ADMIN CALLBACKS
# ============================================================
def _admin_only(uid: int) -> bool:
    return uid in ADMIN_IDS


async def _admin_show_firebases(q, page: int = 0):
    text = _build_admin_fb_text(page)
    await q.edit_message_text(text, parse_mode="Markdown",
                              reply_markup=admin_firebases_kb(page))
    await _start_admin_panel_live_task(
        q.get_bot(), q.from_user.id, q.message.chat_id, q.message.message_id)


async def _admin_callback_impl(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global global_fb_list, maintenance_mode, _last_refresh_time
    global _SHARED_CONFIG_SYNC_TASK
    q = update.callback_query
    uid = q.from_user.id
    if not _admin_only(uid):
        await _answer_callback_once(q, "Admin only.", show_alert=True)
        return
    data = q.data

    if data == "admin_referral_reward":
        context.user_data["admin_action"] = "referral_reward"
        await q.edit_message_text(
            f"🎁 <b>REFERRAL REWARD</b>\n\n"
            f"Current reward: <b>{html_escape(format_referral_reward())}</b>\n\n"
            "नई reward hours में भेजें।\n"
            "Example: <code>1</code>, <code>3</code>, <code>4</code>\n"
            "0.5 = 30 minutes",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return

    if data == "admin_adjust_time":
        context.user_data["admin_action"] = "adjust_time"
        await q.edit_message_text(
            "⏱ <b>ADD / REDUCE USER TIME</b>\n\n"
            "Format भेजें:\n<code>USER_ID HOURS</code>\n\n"
            "✅ Add: <code>123456789 24</code>\n"
            "➖ Reduce: <code>123456789 -6</code>\n\n"
            "Negative hours से access time घटेगा। 0.5 = 30 minutes.",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return

    if data == "admin_user_detail":
        context.user_data["admin_action"] = "user_detail"
        await q.edit_message_text(
            "🆔 <b>USER DETAIL</b>\n\n"
            "User ID भेजो।\n"
            "Example: <code>7998643430</code>",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return

    if data == "admin_ban_user":
        context.user_data["admin_action"] = "ban_user"
        await q.edit_message_text(
            "🚫 <b>BAN / UNBAN USER</b>\n\n"
            "User ID भेजें (केवल number)।\n"
            "इसके बाद BAN या UNBAN button दबाएँ।",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return

    if data.startswith("admin_apply_ban:"):
        parts = data.split(":", 2)
        if len(parts) != 3 or not parts[1].isdigit() or parts[2] not in ("ban", "unban"):
            await _answer_callback_once(q, "❌ Invalid ban action.", show_alert=True)
            return
        target_uid = int(parts[1])
        action = parts[2]
        rec = _ensure_user_record(target_uid)
        await _refresh_shared_user_record(target_uid)
        rec = _ensure_user_record(target_uid)
        rec["banned"] = action == "ban"
        _mark_shared_users_dirty(target_uid)
        _save_referral_db()
        status_text = "BANNED" if action == "ban" else "UNBANNED"
        explanation = ("अब यह user bot use नहीं कर पाएगा।" if action == "ban"
                       else "अब यह user normal bot use कर सकता है।")
        await q.edit_message_text(
            f"🚫 <b>{status_text}</b>\n\n"
            f"👤 User: <code>{target_uid}</code>\n\n{explanation}",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                styled_button("🚫 और Ban/Unban", "admin_ban_user", "danger"),
                styled_button("🔙 ADMIN PANEL", "admin_back", "primary")
            ]]))
        try:
            notice = ("🚫 <b>आपका account ban कर दिया गया है।</b>" if action == "ban"
                      else "✅ <b>आपका account unban कर दिया गया है।</b>")
            await context.bot.send_message(target_uid, notice, parse_mode="HTML")
        except Exception as exc:
            logger.info("ban status notify failed for %s: %s", target_uid, exc)
        return

    if data == "admin_payment_settings":
        await q.edit_message_text(_payment_plan_summary(), parse_mode="HTML",
                                  reply_markup=payment_admin_kb())
        return
    if data == "admin_toggle_upi":
        account = _default_upi_account()
        if not PAYMENT_CONFIG.get("upi_enabled", False) and not account.get("upi_id"):
            await _answer_callback_once(q, "पहले UPI ID configure करें।", show_alert=True)
            return
        PAYMENT_CONFIG["upi_enabled"] = not PAYMENT_CONFIG.get("upi_enabled", False)
        _save_payment_config()
        state = "ENABLED" if PAYMENT_CONFIG["upi_enabled"] else "DISABLED"
        await q.edit_message_text(f"🇮🇳 <b>UPI PAYMENT {state}</b>", parse_mode="HTML",
                                  reply_markup=payment_admin_kb())
        return
    if data == "admin_toggle_usdt":
        PAYMENT_CONFIG["usdt_enabled"] = not PAYMENT_CONFIG.get("usdt_enabled", False)
        _save_payment_config()
        state = "ENABLED" if PAYMENT_CONFIG["usdt_enabled"] else "DISABLED"
        await q.edit_message_text(
            f"💵 <b>USDT PAYMENT {state}</b>", parse_mode="HTML",
            reply_markup=payment_admin_kb())
        return
    if data == "admin_inr_pricing":
        await q.edit_message_text("💰 <b>INR PRICING PLANS</b>", parse_mode="HTML",
                                  reply_markup=payment_pricing_admin_kb("inr"))
        return
    if data == "admin_usd_pricing":
        await q.edit_message_text("💵 <b>USD PRICING</b>\n\nNetwork choose करो:", parse_mode="HTML",
                                  reply_markup=payment_usd_admin_kb())
        return
    if data.startswith("admin_usd_network:"):
        net = data.split(":", 1)[1]
        context.user_data["payment_plan_network"] = net
        cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(net, {})
        plans = list(cfg.get("plans", []))
        rows = []
        for plan in plans:
            rows.append([styled_button(
                f"📦 {_plan_duration(plan.get('hours', 0))} · {plan.get('price', 0)} USDT",
                f"admin_payment_edit_plan:usdt:{net}:{plan.get('id')}", "primary"),
                styled_button("🗑", f"admin_payment_delete_plan:usdt:{net}:{plan.get('id')}", "danger")])
        rows.append([styled_button("➕ ADD PLAN", f"admin_payment_add_plan:usdt:{net}", "success")])
        rows.append([styled_button("🔙 USD PRICING", "admin_usd_pricing", "danger")])
        await q.edit_message_text(f"💵 <b>{net.upper()} PRICING PLANS</b>", parse_mode="HTML",
                                  reply_markup=InlineKeyboardMarkup(rows))
        return
    if data.startswith("admin_usd_settings:"):
        net = data.split(":", 1)[1]
        context.user_data["payment_network"] = net
        cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(net, {})
        await q.edit_message_text(
            f"⚙️ <b>{net.upper()} SETTINGS</b>\n\n"
            f"Wallet: <code>{html_escape(cfg.get('wallet') or 'Not set')}</code>\n"
            f"QR: {'Set' if cfg.get('qr_file_id') else 'Not set'}",
            parse_mode="HTML", reply_markup=payment_usd_network_settings_kb(net))
        return
    if data.startswith("admin_usd_toggle_network:"):
        net = data.split(":", 1)[1]
        if net not in ("bep20", "trc20"):
            await _answer_callback_once(q, "Invalid network.", show_alert=True)
            return
        cfg = PAYMENT_CONFIG.setdefault("usdt_networks", {}).setdefault(net, {"enabled": False, "wallet": "", "qr_file_id": "", "plans": []})
        if not cfg.get("enabled") and not cfg.get("wallet"):
            await _answer_callback_once(q, "पहले इस network का wallet configure करें।", show_alert=True)
            return
        cfg["enabled"] = not bool(cfg.get("enabled"))
        _save_payment_config()
        await q.edit_message_text(
            f"⚙️ <b>{net.upper()} SETTINGS</b>\n\n"
            f"Wallet: <code>{html_escape(cfg.get('wallet') or 'Not set')}</code>\n"
            f"QR: {'Set' if cfg.get('qr_file_id') else 'Not set'}",
            parse_mode="HTML", reply_markup=payment_usd_network_settings_kb(net))
        return
    if data.startswith("admin_usd_wallet:"):
        net = data.split(":", 1)[1]
        context.user_data["payment_admin_action"] = "usdt_wallet_network"
        context.user_data["payment_network"] = net
        await q.edit_message_text(f"💳 {net.upper()} wallet address भेजो:", parse_mode="HTML",
                                  reply_markup=admin_back_kb())
        return
    if data.startswith("admin_usd_qr:"):
        net = data.split(":", 1)[1]
        context.user_data["payment_admin_action"] = "usdt_qr_network"
        context.user_data["payment_network"] = net
        await q.edit_message_text(f"📸 {net.upper()} payment QR photo भेजो:", parse_mode="HTML",
                                  reply_markup=admin_back_kb())
        return
    if data.startswith("admin_payment_delete_plan:"):
        parts = data.split(":")
        method = parts[1]
        if method == "usdt" and len(parts) == 4:
            plans = PAYMENT_CONFIG.get("usdt_networks", {}).get(parts[2], {}).get("plans", [])
            plan_id = parts[3]
            back = f"admin_usd_network:{parts[2]}"
        else:
            plans = PAYMENT_CONFIG.get("inr_plans", [])
            plan_id = parts[2]
            back = "admin_inr_pricing"
        plans[:] = [p for p in plans if str(p.get("id")) != plan_id]
        _save_payment_config()
        await q.edit_message_text("🗑 Pricing plan deleted.", parse_mode="HTML",
                                  reply_markup=InlineKeyboardMarkup([[styled_button("🔙 BACK", back, "danger")]]))
        return
    if data.startswith("admin_payment_edit_plan:"):
        parts = data.split(":")
        method = parts[1]
        network = parts[2] if method == "usdt" and len(parts) == 4 else ""
        plan_id = parts[3] if network else parts[2]
        if method == "usdt":
            plans = (PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {}).get("plans", [])
                     if network else PAYMENT_CONFIG.get("usdt_plans", []))
        else:
            plans = PAYMENT_CONFIG.get("inr_plans", [])
        plan = next((item for item in plans if str(item.get("id")) == plan_id), None)
        if not plan:
            await _answer_callback_once(q, "Plan नहीं मिला।", show_alert=True)
            return
        context.user_data["payment_plan_edit"] = {
            "method": method, "network": network, "plan_id": plan_id,
        }
        context.user_data["payment_admin_action"] = "plan_edit_price"
        currency = "₹" if method == "inr" else "USDT"
        await q.edit_message_text(
            f"✏️ <b>EDIT {currency} PRICE</b>\n\n"
            f"Plan: {_plan_duration(plan.get('hours', 0))}\n"
            f"Current price: <b>{plan.get('price', 0)} {currency}</b>\n\n"
            "नई positive price भेजें।",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return
    if data.startswith("admin_payment_add_plan:"):
        parts = data.split(":")
        method = parts[1]
        context.user_data["payment_admin_action"] = "plan_hours"
        context.user_data["payment_plan_method"] = method
        if method == "usdt" and len(parts) > 2:
            context.user_data["payment_plan_network"] = parts[2]
        await q.edit_message_text(
            f"➕ <b>ADD {'INR' if method == 'inr' else 'USDT'} PLAN</b>\n\n"
            "पहले duration hours में भेजो।\nExample: <code>24</code>",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return
    if data == "admin_upi_manager":
        await q.edit_message_text("💳 <b>UPI PAYMENTS</b>\n\nहर UPI payment के लिए default या delete चुनें:",
                                  parse_mode="HTML", reply_markup=upi_admin_kb())
        return
    if data == "admin_upi_add":
        context.user_data["payment_admin_action"] = "upi_add_id"
        await q.edit_message_text("➕ <b>ADD UPI PAYMENT</b>\n\nनया UPI ID भेजो:",
                                  parse_mode="HTML", reply_markup=admin_back_kb())
        return
    if data.startswith("admin_upi_noop:"):
        await _answer_callback_once(q, "ऊपर से SET DEFAULT या DELETE चुनें।")
        return
    if data.startswith("admin_upi_default:"):
        aid = data.split(":", 1)[1]
        accounts = PAYMENT_CONFIG.get("upi_accounts", [])
        if any(a.get("id") == aid for a in accounts):
            for account in accounts:
                account["is_default"] = account.get("id") == aid
            _sync_default_upi_legacy_fields()
            _save_payment_config()
        await q.edit_message_text("✅ Default UPI updated.", parse_mode="HTML", reply_markup=upi_admin_kb())
        return
    if data.startswith("admin_upi_delete:"):
        aid = data.split(":", 1)[1]
        accounts = PAYMENT_CONFIG.get("upi_accounts", [])
        removed = next((a for a in accounts if a.get("id") == aid), None)
        if removed:
            accounts.remove(removed)
            if removed.get("is_default") and accounts:
                accounts[0]["is_default"] = True
            if not accounts:
                PAYMENT_CONFIG["upi_enabled"] = False
            _sync_default_upi_legacy_fields()
            _save_payment_config()
        await q.edit_message_text("🗑 UPI payment deleted.", parse_mode="HTML", reply_markup=upi_admin_kb())
        return
    if data == "admin_payment_set_upi":
        context.user_data["payment_admin_action"] = "upi"
        await q.edit_message_text(
            "💳 अपना UPI ID भेजो।\nExample: <code>name@upi</code>",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return
    if data == "admin_payment_set_usdt":
        context.user_data["payment_admin_action"] = "usdt_wallet"
        await q.edit_message_text(
            "💵 USDT wallet address भेजो।\nFormat: <code>TRC20 wallet</code>",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return
    if data in ("admin_payment_set_upi_qr", "admin_payment_set_usdt_qr"):
        context.user_data["payment_admin_action"] = (
            "upi_qr" if data.endswith("upi_qr") else "usdt_qr")
        await q.edit_message_text(
            "📸 अब payment QR की photo भेजो।\n\n"
            "यह QR केवल selected payment method में दिखेगा।",
            parse_mode="HTML", reply_markup=admin_back_kb())
        return
    if data == "admin_pending_payments":
        pending = PAYMENT_CONFIG.get("pending_payments", {})
        items = [(key, value) for key, value in pending.items()
                 if value.get("status") == "pending"]
        if not items:
            await q.edit_message_text("📋 <b>PENDING PAYMENTS</b>\n\nकोई pending payment नहीं है।",
                                      parse_mode="HTML", reply_markup=admin_back_kb())
            return
        lines = [f"📋 <b>PENDING PAYMENTS ({len(items)})</b>", ""]
        rows = []
        for pay_id, pay in items[:20]:
            lines.append(
                f"<code>{pay_id}</code> — {html_escape(str(pay.get('duration')))} / "
                f"{html_escape(str(pay.get('amount')))}")
            rows.append([styled_button(f"🔎 {pay_id}", f"admin_payment_view:{pay_id}", "primary")])
        rows.append([styled_button("🔙 ADMIN PANEL", "admin_back", "danger")])
        await q.edit_message_text("\n".join(lines), parse_mode="HTML",
                                  reply_markup=InlineKeyboardMarkup(rows))
        return
    if data.startswith("admin_payment_view:"):
        pay_id = data.split(":", 1)[1]
        pay = PAYMENT_CONFIG.get("pending_payments", {}).get(pay_id)
        if not pay or pay.get("status") != "pending":
            await _answer_callback_once(q, "Payment unavailable.", show_alert=True)
            return
        await q.edit_message_text(
            f"💰 <b>PAYMENT REQUEST</b>\n\n"
            f"🆔 User: <code>{pay.get('user_id')}</code>\n"
            f"📦 Plan: <b>{html_escape(str(pay.get('duration')))}</b>\n"
            f"💵 Amount: <b>{html_escape(str(pay.get('amount')))}</b>\n"
            f"💳 Method: <b>{html_escape(str(pay.get('method')))}</b>\n"
            f"🕒 {html_escape(str(pay.get('created_at')))}\n\n"
            "Payment screenshot user ने भेजा है। नीचे approve/reject करो।",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                styled_button("✅ APPROVE", f"admin_payment_approve:{pay_id}", "success"),
                styled_button("❌ REJECT", f"admin_payment_reject:{pay_id}", "danger"),
            ], [styled_button("🔙 PENDING", "admin_pending_payments", "primary")]]))
        return
    if data.startswith("admin_payment_approve:") or data.startswith("admin_payment_reject:"):
        action, pay_id = data.split(":", 1)
        pay = PAYMENT_CONFIG.get("pending_payments", {}).get(pay_id)
        if not pay or pay.get("status") != "pending":
            await _answer_callback_once(q, "Already processed or missing.", show_alert=True)
            return
        if action.endswith("approve"):
            plan_key = "usdt_plans" if str(pay.get("method", "")).lower() == "usdt" else "inr_plans"
            network = str(pay.get("network", ""))
            plan_list = (PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {}).get("plans", [])
                         if str(pay.get("method", "")).lower() == "usdt" and network
                         else PAYMENT_CONFIG.get(plan_key, []))
            plan = next((p for p in plan_list
                         if str(p.get("id")) == str(pay.get("plan_id"))), None)
            hours = float((plan or {}).get("hours", pay.get("hours", 0)))
            try:
                await _refresh_shared_user_record(int(pay["user_id"]))
                grant_access(int(pay["user_id"]), int(hours * 3600))
                pay["status"] = "approved"
                _save_payment_config()
            except Exception as exc:
                logger.exception("payment approval state update failed: %s", exc)
                await _answer_callback_once(
                    q, "Approval failed; payment is still pending.", show_alert=True)
                return
            final_status = "✅ <b>APPROVED</b>"
            try:
                await context.bot.send_message(
                    chat_id=int(pay["user_id"]),
                    text=_bold_blockquote(
                        "✅ 𝗣𝗔𝗬𝗠𝗘𝗡𝗧 𝗔𝗣𝗣𝗥𝗢𝗩𝗘𝗗\n\n"
                        f"📦 Plan: {pay.get('duration')}\n"
                        f"⏱ Access added: {_plan_duration(hours)}\n\n"
                        "अब आप Get Number use कर सकते हैं।"),
                    parse_mode="HTML",
                    reply_markup=connect_inline_kb(int(pay["user_id"])))
            except Exception as exc:
                logger.warning("payment approval notify failed: %s", exc)
        else:
            pay["status"] = "rejected"
            _save_payment_config()
            final_status = "❌ <b>REJECTED</b>"
            try:
                await context.bot.send_message(
                    chat_id=int(pay["user_id"]),
                    text="❌ <b>Payment Rejected</b>\n\nScreenshot verify नहीं हो सका। सही payment screenshot भेजकर दोबारा try करो।",
                    parse_mode="HTML",
                    reply_markup=connect_inline_kb(int(pay["user_id"])))
            except Exception as exc:
                logger.warning("payment rejection notify failed: %s", exc)
        final_request = (
            f"💰 <b>NEW PAYMENT REQUEST</b>\n\n"
            f"🆔 Payment: <code>{html_escape(str(pay_id))}</code>\n"
            f"👤 User: <code>{html_escape(str(pay.get('user_id')))}</code>\n"
            f"📦 Plan: <b>{html_escape(str(pay.get('duration')))}</b>\n"
            f"💵 Amount: <b>{html_escape(str(pay.get('amount')))}</b>\n"
            f"💳 Method: <b>{html_escape(str(pay.get('method')))}</b>\n"
            f"🕒 {html_escape(str(pay.get('created_at')))}\n\n"
            f"{final_status}")
        await _safe_edit_callback_message(
            q, final_request, parse_mode="HTML", reply_markup=None)
        return

    if not (data == "admin_manage_fb"
            or data.startswith("admin_fb_refresh:")
            or data.startswith("admin_fb_info:")
            or data.startswith("admin_fb_delete:")):
        _stop_admin_panel_live_task(uid)

    # ---------- GIFT ACCESS MENU ----------
    if data == "admin_gift_access":
        await q.edit_message_text(
            "🎁 *Gift Access*\n\n"
            "Kaise gift karna hai?\n\n"
            "👤 *Single User* — ek user ko hours ke hisaab se access do\n"
            "👥 *All Users* — sabhi users ko same hours do\n\n"
            "Neeche se option chuno:",
            parse_mode="Markdown", reply_markup=admin_gift_kb())
        return

    if data == "admin_gift_single":
        context.user_data["admin_action"] = "gift_single"
        await q.edit_message_text(
            "👤 *Gift Single User*\n\n"
            "Format bhejein:\n"
            "`<user_id> <hours>`\n\n"
            "Example:\n"
            "`123456789 5`\n\n"
            "Iska matlab: user 123456789 ko 5 ghante ka access.\n\n"
            "📌 *Hours float bhi ho sakte hain* (e.g. `0.5` = 30 min)",
            parse_mode="Markdown", reply_markup=admin_gift_kb())
        return

    if data == "admin_gift_all":
        context.user_data["admin_action"] = "gift_all"
        await q.edit_message_text(
            "👥 *Gift All Users*\n\n"
            f"Sirf hours likh kar bhejein.\n"
            f"Total users: `{len(known_users)}`\n\n"
            "Example:\n"
            "`5`\n\n"
            "Iska matlab: sabhi users ko 5 ghante ka access.\n\n"
            "📌 *Hours float bhi ho sakte hain* (e.g. `0.5` = 30 min)",
            parse_mode="Markdown", reply_markup=admin_gift_kb())
        return

    if data == "admin_toggle_maintenance":
        maintenance_mode = not maintenance_mode
        _save_maintenance_mode()
        notice = (_bold_blockquote("🛠️ 𝗠𝗔𝗜𝗡𝗧𝗘𝗡𝗔𝗡𝗖𝗘 𝗠𝗢𝗗𝗘 𝗢𝗡 ⚙️")
                  if maintenance_mode
                  else _bold_blockquote("✅ 𝗕𝗢𝗧 𝗠𝗔𝗜𝗡𝗧𝗘𝗡𝗔𝗡𝗖𝗘 𝗠𝗢𝗗𝗘 𝗢𝗙𝗙"))
        sent = failed = 0
        for target_uid in list(known_users):
            try:
                await context.bot.send_message(chat_id=target_uid,
                                                text=notice, parse_mode="HTML")
                sent += 1
            except Exception as exc:
                failed += 1
                logger.info("maintenance notice failed for %s: %s", target_uid, exc)
        await q.edit_message_text(
            f"{notice}\n\n📨 Sent: {sent}\n❌ Failed: {failed}",
            parse_mode="HTML", reply_markup=admin_panel_kb())
        return

    if data == "admin_back":
        context.user_data.pop("admin_action", None)
        await q.edit_message_text(
            "🛠 *Admin Panel*\n\nSelect an action:",
            parse_mode="Markdown", reply_markup=admin_panel_kb())
        return

    if data == "admin_stats":
        await q.edit_message_text(
            "📊 *Bot Statistics*\n\n"
            f"👥 Total users: `{len(known_users)}`\n"
            f"🔗 Firebases: `{len(global_fb_list)}`\n"
            f"🔗 Force-join channels: `{len(REQUIRED_CHANNELS)}`\n"
            f"💾 Active sessions: `{len(user_sessions)}`\n",
            parse_mode="Markdown", reply_markup=admin_back_kb())
        return

    if data == "admin_add_firebase":
        if len(global_fb_list) >= MAX_FIREBASES:
            await _answer_callback_once(q, f"Max {MAX_FIREBASES} Firebase allowed.", show_alert=True)
            return
        context.user_data["admin_action"] = "add_firebase"
        await q.edit_message_text(
            "➕ *Add Firebase*\n\n"
            "Firebase Realtime Database URL bhejein.\n"
            "Example: `https://xxx-default-rtdb.firebaseio.com`",
            parse_mode="Markdown", reply_markup=admin_back_kb())
        return

    if data == "admin_bulk_add_firebase":
        if len(global_fb_list) >= MAX_FIREBASES:
            await _answer_callback_once(q, f"Max {MAX_FIREBASES} Firebase allowed.", show_alert=True)
            return
        context.user_data["admin_action"] = "bulk_add_firebase"
        await q.edit_message_text(
            "📦 *Bulk Add Firebase*\n\n"
            "Har Firebase Realtime Database URL ko alag line mein bhejein "
            "(comma-separated URLs bhi chalega).\n\n"
            "Example:\n"
            "`https://project-one-default-rtdb.firebaseio.com\n"
            "https://project-two-default-rtdb.firebaseio.com`\n\n"
            f"Maximum {MAX_FIREBASES} total Firebases. Har URL validity check ke baad hi add hoga.",
            parse_mode="Markdown", reply_markup=admin_back_kb())
        return

    if data == "admin_manage_fb":
        await _admin_show_firebases(q, page=0)
        return

    if data.startswith("admin_fb_page:"):
        try:
            page = int(data.split(":", 1)[1])
            await _admin_show_firebases(q, page=page)
        except Exception:
            await _answer_callback_once(q, "Invalid page.", show_alert=True)
        return

    if data == "admin_fb_page_info":
        await _answer_callback_once(q, "Firebase page")
        return

    if data.startswith("admin_fb_refresh:"):
        try:
            idx = int(data.split(":", 1)[1])
            if idx < 0 or idx >= len(global_fb_list):
                await _answer_callback_once(q, "Invalid Firebase.", show_alert=True)
                return
            url, tag = global_fb_list[idx]
            await q.edit_message_text(f"⏳ Refreshing `{tag}`...")
            await refresh_global_device_cache()
            _last_refresh_time = time.monotonic()
            text = _build_admin_fb_text()
            await q.edit_message_text(text, parse_mode="Markdown",
                                      reply_markup=admin_firebases_kb())
            await _start_admin_panel_live_task(
                context.bot, uid, q.message.chat_id, q.message.message_id)
        except Exception as e:
            logger.error("admin_fb_refresh: %s", e)
            await q.edit_message_text("❌ Refresh failed.",
                                      reply_markup=admin_firebases_kb())
        return

    # Firebase: delete requires an explicit confirmation, matching main.py.
    if data.startswith("admin_fb_delete:"):
        try:
            parts = data.split(":")
            idx = int(parts[1])
            page = int(parts[2]) if len(parts) > 2 else 0
        except (IndexError, ValueError):
            await _answer_callback_once(q, "Invalid Firebase.", show_alert=True)
            return
        if idx < 0 or idx >= len(global_fb_list):
            await _answer_callback_once(q, "❌ Firebase nahi mila!", show_alert=True)
            return
        if len(global_fb_list) <= 1:
            await _answer_callback_once(q, "❌ Kam se kam ek Firebase rakhna zaroori hai!", show_alert=True)
            return
        url, tag = global_fb_list[idx]
        counts = (global_device_cache.get("per_fb", {}) or {}).get(tag) or {}
        active = sum(
            1 for info in (global_device_cache.get("devices", {}) or {}).values()
            if isinstance(info, dict)
            and str(info.get("fb_tag", "")) == str(tag)
            and _is_valid_phone(info.get("phone"))
        )
        offline = int(counts.get("offline", 0) or 0)
        await q.edit_message_text(
            "⚠️ *Firebase Delete Confirmation*\n\n"
            f"📝 Name: *{tag}*\n"
            f"🌐 URL: `{url}`\n"
            f"🟢 Online: `{active}`\n"
            f"📱 Total: `{active + offline}`\n\n"
            "❗ Delete करने पर यह Firebase bot की list, cache और सभी user sessions से हट जाएगा।\n"
            "Firebase project का असली data delete नहीं होगा।\n\n"
            "क्या आप sure हैं?",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [styled_button("✅ YES, DELETE", f"admin_fb_delete_ok:{idx}:{page}", "danger")],
                [styled_button("❌ CANCEL", f"admin_fb_delete_cancel:{page}", "primary")],
            ]))
        return

    # Firebase: delete confirmed.
    if data.startswith("admin_fb_delete_ok:"):
        try:
            parts = data.split(":")
            idx = int(parts[1])
            page = int(parts[2]) if len(parts) > 2 else 0
            if idx < 0 or idx >= len(global_fb_list):
                await _answer_callback_once(q, "❌ Firebase nahi mila — shayad pehle se delete ho gaya!", show_alert=True)
                await _admin_show_firebases(q)
                return
            global _DELETED_FIREBASE_URLS, _SHARED_CONFIG_SYNC_TASK
            old_tags_by_url = {url: tag for url, tag in global_fb_list}
            removed = global_fb_list.pop(idx)
            removed_url, removed_tag = removed
            _DELETED_FIREBASE_URLS.add(removed_url)
            global_fb_keys.pop(removed_url, None)
            global_fb_labels.pop(removed_url, None)
            _SHARED_SOURCE_URLS.discard(removed_url)
            _retag_global_firebases()
            devices = global_device_cache.get("devices", {}) or {}
            global_device_cache["devices"] = {
                key: value for key, value in devices.items()
                if not (isinstance(value, dict) and value.get("fb_url") == removed_url)
            }
            global_device_cache["recent_otp_device_ids"] = [
                device_id for device_id in
                (global_device_cache.get("recent_otp_device_ids") or [])
                if device_id in global_device_cache["devices"]
            ]
            global_device_cache["online_count"] = len(global_device_cache["devices"])
            global_device_cache["per_fb"] = {
                tag: value for tag, value in (global_device_cache.get("per_fb", {}) or {}).items()
                if tag != removed_tag
            }
            new_tags_by_url = {url: tag for url, tag in global_fb_list}
            remapped_counts = {}
            for url, new_tag in new_tags_by_url.items():
                old_tag = old_tags_by_url.get(url, new_tag)
                if old_tag in global_device_cache.get("per_fb", {}):
                    remapped_counts[new_tag] = global_device_cache["per_fb"][old_tag]
            global_device_cache["per_fb"] = remapped_counts
            for info in global_device_cache["devices"].values():
                if isinstance(info, dict) and info.get("fb_url") in new_tags_by_url:
                    info["fb_tag"] = new_tags_by_url[info["fb_url"]]
            for session_state in user_sessions.values():
                prior = session_state.get("fb_list", [])
                session_state["fb_list"] = [(url, tag) for url, tag in prior if url != removed_url]
                session_state["devices"] = {
                    key: value for key, value in (session_state.get("devices", {}) or {}).items()
                    if not (isinstance(value, dict) and value.get("fb_url") == removed_url)
                }
                session_state["active_fb_idx"] = min(
                    int(session_state.get("active_fb_idx", 0) or 0),
                    max(0, len(session_state["fb_list"]) - 1))
            # Avoid scheduling a second shared PATCH here; the awaited write
            # immediately below must be the only delete synchronization.
            if not _save_global_firebases(schedule_shared=False):
                logger.error("Firebase delete local save failed: %s", removed_url)
            _save_global_device_cache(global_device_cache)
            stale_sync = _SHARED_CONFIG_SYNC_TASK
            if stale_sync is not None and not stale_sync.done():
                stale_sync.cancel()
                await asyncio.gather(stale_sync, return_exceptions=True)
            _SHARED_CONFIG_SYNC_TASK = None
            sync_result = await _persist_shared_firebase_configs() if _SHARED_DATA_READY else None
            if _SHARED_DATA_READY and sync_result is not True:
                logger.warning("Firebase delete shared sync did not confirm: %s", removed_url)
            # Keep the admin view focused on the live Firebase counts.  Do not
            # replace it with a separate deletion-status message; the admin is
            # already choosing Firebase sources from this panel intentionally.
            total = len(global_fb_list)
            total_pages = max(1, (total + FB_PER_PAGE - 1) // FB_PER_PAGE)
            page = max(0, min(page, total_pages - 1))
            await _admin_show_firebases(q, page=page)
        except Exception as e:
            logger.error("admin_fb_delete: %s", e)
            await _answer_callback_once(q, "Delete failed.", show_alert=True)
        return

    if data.startswith("admin_fb_delete_cancel"):
        page = 0
        if ":" in data:
            try:
                page = int(data.split(":", 1)[1])
            except ValueError:
                page = 0
        await _admin_show_firebases(q, page=page)
        return

    if data.startswith("admin_fb_info:"):
        try:
            idx = int(data.split(":", 1)[1])
            if idx < 0 or idx >= len(global_fb_list):
                await _answer_callback_once(q, "Invalid Firebase.", show_alert=True)
                return
            url, tag = global_fb_list[idx]
            per_fb = global_device_cache.get("per_fb", {}) or {}
            counts = per_fb.get(tag) or {}
            active_numbers = _admin_recent_otp_numbers(tag)
            online = len(active_numbers)
            offline = int(counts.get("offline", 0))
            active_text = "\n".join(f"   • `{number}`" for number in active_numbers) or "   • None"
            await q.edit_message_text(
                f"📋 *{tag}*\n\n"
                f"🟢 Online with OTP ≤{RECENT_OTP_HOURS}h: `{online}`\n"
                f"📱 ACTIVE NUMBER (OTP ≤{RECENT_OTP_HOURS}h):\n{active_text}\n"
                f"🔴 Offline: `{offline}`\n"
                f"📊 Total: `{online + offline}`\n"
                f"🕒 `{global_device_cache.get('updated_at', '')}`",
                parse_mode="Markdown", reply_markup=admin_firebases_kb())
        except Exception as e:
            logger.error("admin_fb_info: %s", e)
            await _answer_callback_once(q, "Load failed.", show_alert=True)
        return

    if data == "admin_channels":
        if REQUIRED_CHANNELS:
            lines = ["📋 *Force-Join Channels*\n"]
            for i, channel in enumerate(REQUIRED_CHANNELS, 1):
                lines.append(f"{i}. `{channel.get('label', channel.get('id'))}`")
            text = "\n".join(lines)
        else:
            text = "📋 *Force-Join Channels*\n\nNo channels configured."
        await q.edit_message_text(text, parse_mode="Markdown",
                                  reply_markup=admin_channels_kb())
        return

    if data == "admin_add_channel":
        context.user_data["admin_action"] = "add_channel"
        await q.edit_message_text(
            "➕ *Add Force-Join Channel*\n\n"
            "Channel username bhejein, example: `@mychannel`\n"
            "Bot ko us channel ka administrator hona chahiye.",
            parse_mode="Markdown", reply_markup=admin_back_kb())
        return

    if data == "admin_broadcast":
        context.user_data["admin_action"] = "broadcast"
        await q.edit_message_text(
            "📢 *Broadcast*\n\n"
            "Broadcast message bhejein. Sabhi users ko send hoga.",
            parse_mode="Markdown", reply_markup=admin_back_kb())
        return

    if data.startswith("admin_remove_channel:"):
        try:
            index = int(data.split(":", 1)[1])
            removed = REQUIRED_CHANNELS.pop(index)
            _save_required_channels()
            await q.edit_message_text(
                f"✅ Removed: `{removed.get('label', removed.get('id'))}`",
                parse_mode="Markdown", reply_markup=admin_channels_kb())
        except (ValueError, IndexError):
            await _answer_callback_once(q, "Invalid channel.", show_alert=True)
        return


# ============================================================
# SMS VIEW
# ============================================================
async def _show_sms_safe(q, info: dict, device_id: str, updated_at: Optional[str] = None):
    """Check Firebase for a new OTP and show only a live OTP alert."""
    fb_url = info.get("fb_url", "")
    real_cid = info.get("real_cid", device_id)
    tag = info.get("fb_tag", "?")

    if not fb_url:
        parsed_tag, parsed_cid = _parse_prefixed(device_id)
        fb_url = _find_fb_url_by_tag(q.from_user.id, parsed_tag)
        if not fb_url:
            await _safe_edit_callback_message(
                q,
                "❌ *Device info missing.*\n\nPlease tap REFRESH.",
                parse_mode="Markdown",
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton("🔄 REFRESH", callback_data="scan_active")],
                    [InlineKeyboardButton("📱 GET NUMBER AGAIN", callback_data="generate_number")],
                ]))
            return
        real_cid = parsed_cid
        tag = parsed_tag

    tap_started = time.time()
    try:
        cache_key = f"{fb_url}|{real_cid}"
        pre_tap_key = _RECENT_OTP_TOP_KEYS.get(cache_key)
        baseline_pairs = await fetch_last_sms(fb_url, real_cid, limit=5)
        baseline_pairs = [
            (key, message) for key, message in baseline_pairs
            if not _is_promotional_sms(_extract_msg_body(message))
        ]
        latest_record = _latest_otp_record(baseline_pairs)
        latest = latest_record[:3] if latest_record else None

        current_top_key = None
        if latest:
            key, message, otp = latest
            current_top_key = (
                str(otp), _extract_msg_sender(message),
                _extract_msg_time(message, key))
            _RECENT_OTP_TOP_KEYS[cache_key] = current_top_key

        # Show only if OTP is within lookback window (recent).
        if latest:
            key, message, otp = latest
            message_age = tap_started - _message_epoch(key, message)
            if 0 <= message_age <= OTP_CHECK_LOOKBACK_SECONDS:
                _RECENT_OTP_SHOWN[cache_key] = (current_top_key, _message_epoch(key, message))
                await _show_live_otp_alert(q, info, device_id, tag, real_cid,
                                           key, message, otp)
                await _refresh_device_card_latest_otp(q, info, device_id)
                return

        # Wait for a new OTP that arrives after the tap.
        known_top_key = current_top_key
        deadline = asyncio.get_running_loop().time() + OTP_CHECK_WAIT_SECONDS
        while asyncio.get_running_loop().time() < deadline:
            await asyncio.sleep(1)
            polled = await fetch_last_sms(fb_url, real_cid, limit=15)
            polled = [
                (key, message) for key, message in polled
                if not _is_promotional_sms(_extract_msg_body(message)) and not _is_bank_sms(_extract_msg_body(message))
            ]
            polled_record = _latest_otp_record(polled)
            if polled_record:
                key, message, otp, polled_epoch = polled_record
                # Only show if this OTP arrived after the tap
                if polled_epoch > tap_started:
                    await _show_live_otp_alert(q, info, device_id, tag, real_cid,
                                               key, message, otp)
                    await _refresh_device_card_latest_otp(q, info, device_id)
                    return

        # Match main.py: no-result is silent and the device card stays visible.
        return
    except Exception as exc:
        logger.warning("one-time OTP check failed device=%s: %s", device_id, exc)
        # A transient Firebase error must not replace the device card with an
        # error message; the user can tap CHECK OTP again.
        return


def _otp_message_fingerprint(ts_key: str, message: dict) -> str:
    """Stable identity for a Firebase message used by the tap-only OTP check."""
    return "|".join((
        str(ts_key),
        _extract_msg_sender(message),
        _extract_msg_body(message),
        _extract_msg_time(message, ts_key),
    ))



def _otp_message_fingerprint(ts_key: str, message: dict) -> str:
    """Stable identity for a Firebase message used by the tap-only OTP check."""
    return "|".join((
        str(ts_key),
        _extract_msg_sender(message),
        _extract_msg_body(message),
        _extract_msg_time(message, ts_key),
    ))


async def _show_live_otp_alert(q, info: dict, device_id: str, tag: str,
                               real_cid: str, key: str, message: dict, otp: str):
    """Render one newly received OTP in the live-SMS alert format."""
    sender = _extract_msg_sender(message)
    body = _extract_msg_body(message) or "(no message body)"
    when = _extract_msg_time(message, key).replace(" | ", " • ")
    alert_text = (
        "💬 ʟɪᴠᴇ ꜱᴍꜱ ʀᴇᴄᴇɪᴠᴇᴅ!\n"
        "〰️〰️〰️〰️〰️〰️〰️〰️〰️〰️\n\n"
        f"📱 ꜰrom: {html_escape(sender)}\n"
        f"⏱️ ᴛime: {html_escape(when)}\n\n"
        f"{html_escape(body)}\n\n"
        f"🔑 ᴏᴛᴘ ᴅᴇᴛᴇᴄᴛᴇᴅ: <code>{html_escape(str(otp))}</code>"
    )
    await q.get_bot().send_message(
        chat_id=q.message.chat_id,
        text=alert_text,
        parse_mode="HTML")


# SMS Monitoring state
# SMS Monitoring (shared poller design — 50+ users safe):
# Pehle har user ka apna poller hota tha (ek hi device par 5 users = 5 alag
# Firebase polls). Ab ek device = ek hi poller; saare subscribers usi ek
# poll se alert paate hain. Poller apna HTTP session reuse karta hai aur
# global semaphore se concurrent fetches limited rehte hain.
_SMS_MONITORS: Dict[int, Dict[str, object]] = {}
_DEVICE_POLLERS: Dict[str, asyncio.Task] = {}
_DEVICE_SUBSCRIBERS: Dict[str, Set[int]] = {}
_SMS_FETCH_SEMAPHORE = asyncio.Semaphore(SMS_MONITOR_MAX_CONCURRENT)
_DEVICE_POLLERS_LOCK = asyncio.Lock()


async def _device_poller_loop(bot, chat_id: int, info: dict, device_id: str):
    """Ek device ke liye shared poller: har poll par saare subscribers ko alert."""
    fb_url = info.get("fb_url", "")
    real_cid = info.get("real_cid", device_id)
    last_otp = None
    last_epoch = 0.0
    # Baseline: monitor start hone se PEHLE ka OTP purana hai, usko alert
    # NAHI bhejna. Sirf PEHLE poll pe mile hue OTP ko baseline bana denge
    # (silent). Agar pehle poll pe koi OTP na mile, to baseline baad me
    # aane wale pehle OTP ko NAHI khayega — wo asli naya OTP hoga, uska
    # alert jayega. (Pehle ye bug tha: khaali device par pehla asli OTP
    # chupchaap baseline ban jata tha aur detect miss hota tha.)
    baseline_done = False
    first_poll_done = False
    monitor_started_at = time.time()
    session = aiohttp.ClientSession(
        timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
    try:
        while True:
            subscribers = list(_DEVICE_SUBSCRIBERS.get(device_id) or ())
            if not subscribers:
                break
            try:
                async with _SMS_FETCH_SEMAPHORE:
                    pairs = await fetch_last_sms(
                        fb_url, real_cid, limit=5, session=session)
            except Exception:
                pairs = []
            pairs = [(k, m) for k, m in pairs if not _is_promotional_sms(_extract_msg_body(m)) and not _is_bank_sms(_extract_msg_body(m))]
            record = _latest_otp_record(pairs)
            is_first_poll = not first_poll_done
            first_poll_done = True
            if record:
                key, message, otp, epoch = record
                if is_first_poll and not baseline_done:
                    # Sirf PEHLE poll ka existing OTP baseline hai (silent)
                    baseline_done = True
                    last_otp = otp
                    # Epoch bhi yaad rakho taaki purana OTP dobara alert na bane
                    last_epoch = epoch or 0.0
                elif otp != last_otp and (not epoch or epoch > monitor_started_at - 5 or epoch > last_epoch):
                    last_otp = otp
                    last_epoch = epoch or last_epoch
                    sender = _extract_msg_sender(message)
                    body = _extract_msg_body(message)
                    when = _extract_msg_time(message, key)
                    alert = (
                        f"📡 <b>NEW OTP RECEIVED</b>\n\n"
                        f"📱 From: {html_escape(sender)}\n"
                        f"🕐 Time: {html_escape(when)}\n\n"
                        f"{html_escape(body)}\n\n"
                        f"🔑 OTP: <code>{html_escape(str(otp))}</code>"
                    )
                    for sub_uid in subscribers:
                        sub_chat = _SMS_MONITORS.get(sub_uid, {}).get("chat_id")
                        if sub_chat is None:
                            continue
                        try:
                            await bot.send_message(
                                chat_id=sub_chat, text=alert, parse_mode="HTML")
                        except Exception:
                            pass
            await asyncio.sleep(SMS_MONITOR_POLL_INTERVAL)
    except asyncio.CancelledError:
        pass
    finally:
        try:
            await session.close()
        except Exception:
            pass
        _DEVICE_POLLERS.pop(device_id, None)
        _DEVICE_SUBSCRIBERS.pop(device_id, None)


async def _sms_monitor_loop(bot, chat_id: int, info: dict, device_id: str):
    """Compatibility wrapper: purana per-user loop ab shared poller chalata hai."""
    await _device_poller_loop(bot, chat_id, info, device_id)


async def _start_sms_monitor(q, info: dict, device_id: str, silent: bool = False):
    """User ko device poller se jodo (device pehle se poll ho raha ho to reuse)."""
    uid = q.from_user.id
    chat_id = q.message.chat_id
    # Pehle wala subscription hatao (user kisi aur device par switch kar raha ho)
    old = _SMS_MONITORS.pop(uid, None)
    if old:
        old_device = str(old.get("device_id") or "")
        old_subs = _DEVICE_SUBSCRIBERS.get(old_device)
        if old_subs is not None:
            old_subs.discard(uid)
    _SMS_MONITORS[uid] = {"device_id": device_id, "chat_id": chat_id}
    async with _DEVICE_POLLERS_LOCK:
        _DEVICE_SUBSCRIBERS.setdefault(device_id, set()).add(uid)
        task = _DEVICE_POLLERS.get(device_id)
        if task is None or task.done():
            task = asyncio.create_task(
                _device_poller_loop(q.get_bot(), chat_id, info, device_id))
            _DEVICE_POLLERS[device_id] = task
    if not silent:
        await q.edit_message_text(
            f"📡 <b>MONITORING STARTED</b>\n\n"
            f"Number: {info.get('phone', 'N/A')}\n\n"
            f"New OTPs will be sent here automatically.",
            parse_mode="HTML",
            reply_markup=sms_view_kb(device_id))


async def _stop_sms_monitor(q, device_id: str):
    """Stop monitoring: user ko poller se hatao; poller tab band hoga jab koi subscriber na bache."""
    uid = q.from_user.id
    _SMS_MONITORS.pop(uid, None)
    subs = _DEVICE_SUBSCRIBERS.get(device_id)
    if subs is not None:
        subs.discard(uid)
    await q.edit_message_text(
        "🛑 <b>MONITORING STOPPED</b>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [styled_button("🔙 BACK TO NUMBER", f"dev:{device_id}", "danger")]
        ]))

async def _refresh_device_card_latest_otp(q, info: dict, device_id: str):
    """Refresh only the existing device card after a successful OTP alert."""
    try:
        text, markup, _ = _build_device_view(device_id, info)
        await q.message.edit_text(text, parse_mode="Markdown", reply_markup=markup)
    except BadRequest as exc:
        if "message is not modified" not in str(exc).lower():
            logger.debug("latest OTP card refresh failed: %s", exc)
    except Exception as exc:
        logger.debug("latest OTP card refresh failed: %s", exc)


# ============================================================
# MENU CALLBACK
# ============================================================
async def _show_user_payment_detail(q, context, method: str, plan: dict):
    uid = q.from_user.id
    hours = float(plan.get("hours", 0))
    duration = _plan_duration(hours)
    if method == "usdt":
        amount = plan.get("price", 0)
        currency = "USDT"
        network = context.user_data.get("payment_network_for_detail", "trc20")
        network_cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {})
        wallet = network_cfg.get("wallet") or PAYMENT_CONFIG.get("usdt_wallet") or "Not configured"
        payment_text = (
            f"💵 <b>USDT PAYMENT</b>\n"
            f"🌐 Network: <b>{html_escape(str(network))}</b>\n"
            f"👛 Wallet:\n<code>{html_escape(str(wallet))}</code>"
        )
    else:
        amount = plan.get("price", 0)
        currency = "₹"
        upi_account = _default_upi_account()
        payment_text = (
            "🇮🇳 <b>UPI PAYMENT</b>\n"
            f"💳 UPI ID: <code>{html_escape(upi_account.get('upi_id') or 'Not configured')}</code>"
        )
    context.user_data["awaiting_payment_screenshot"] = {
        "method": method, "plan_id": plan.get("id"),
        "network": context.user_data.pop("payment_network_for_detail", "")}
    # Remember the exact plan list this detail came from so the PLANS back
    # button returns there. (payment_usdt alone opens the network picker,
    # which made the old f"payment_{method}" back button land in the
    # wrong place for USDT.)
    context.user_data["payment_detail_back"] = {
        "method": method,
        "network": context.user_data.get("awaiting_payment_screenshot", {}).get("network", ""),
    }
    text = (
        f"📦 <b>{duration}</b>\n\n"
        f"⏱ Duration: <b>{duration}</b>\n"
        f"💰 Amount: <b>{currency}{amount}</b>\n\n"
        f"{payment_text}\n\n"
        "❶ Payment complete करो\n"
        "❷ Payment screenshot भेजो\n"
        "❸ Admin approval के बाद access तुरंत activate होगा।"
    )
    markup = InlineKeyboardMarkup([[
        styled_button("🔙 PLANS", "payment_back", "primary"),
        styled_button("🏠 MENU", "main_menu", "danger"),
    ]])
    qr_id = (_default_upi_account().get("qr_file_id") if method == "upi"
             else PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {}).get("qr_file_id")
             or PAYMENT_CONFIG.get("usdt_qr_file_id"))
    if qr_id:
        try:
            await q.message.reply_photo(photo=qr_id, caption=text,
                                        parse_mode="HTML", reply_markup=markup)
            await q.message.delete()
            return
        except Exception:
            pass
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=markup)


async def _user_feature_callback(update: Update, context: ContextTypes.DEFAULT_TYPE, data: str):
    q = update.callback_query
    uid = q.from_user.id
    # Acknowledge immediately so Telegram does not leave the button spinner
    # running while a QR photo/message operation is being performed.
    try:
        await _answer_callback_once(q, )
    except Exception:
        pass
    if data == "payment_unavailable":
        await _replace_callback_with_text(
            q,
            "⚠️ <b>Payment methods are not configured yet.</b>",
            parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[
                styled_button("🔙 MENU", "main_menu", "danger")]]))
        return True
    if data.startswith("payment_no_plans:"):
        await _replace_callback_with_text(
            q,
            "⚠️ <b>No payment plans are available right now.</b>",
            parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[
                styled_button("🔙 PAYMENT METHODS", "buy_access", "primary")]]))
        return True
    if data == "buy_access":
        await _replace_callback_with_text(
            q,
            "🛒 <b>BUY ACCESS</b>\n\nPayment method choose करो:",
            parse_mode="HTML", reply_markup=payment_methods_kb())
        return True
    if data in ("payment_upi", "payment_usdt"):
        method = "upi" if data == "payment_upi" else "usdt"
        if method == "usdt":
            await _replace_callback_with_text(
                q,
                "💵 <b>USD PAYMENT</b>\n\nBEP20 या TRC20 network choose करो:",
                parse_mode="HTML", reply_markup=payment_usd_networks_kb())
            return True
        await _replace_callback_with_text(
            q,
            f"📦 <b>{'UPI / INR' if method == 'upi' else 'USDT / DOLLAR'} PLANS</b>\n\nPlan choose करो:",
            parse_mode="HTML", reply_markup=payment_plans_kb(method))
        return True
    if data == "payment_back":
        back = context.user_data.get("payment_detail_back") or {}
        method = back.get("method", "upi")
        network = back.get("network", "")
        if method == "usdt" and network:
            cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {})
            rows = []
            for plan in cfg.get("plans", []):
                rows.append([styled_button(f"📦 {_plan_duration(plan.get('hours', 0))} — {plan.get('price', 0)} USDT",
                                           f"payment_plan:usdt:{network}:{plan.get('id')}", "primary")])
            rows.append([styled_button("🔙 NETWORKS", "payment_usdt", "danger")])
            await _replace_callback_with_text(
                q, f"💵 <b>{network.upper()} USD PLANS</b>\n\nPlan choose करो:",
                parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))
            return True
        if method == "usdt":
            await _replace_callback_with_text(
                q,
                "💵 <b>USD PAYMENT</b>\n\nBEP20 या TRC20 network choose करो:",
                parse_mode="HTML", reply_markup=payment_usd_networks_kb())
            return True
        await _replace_callback_with_text(
            q,
            "📦 <b>UPI / INR PLANS</b>\n\nPlan choose करो:",
            parse_mode="HTML", reply_markup=payment_plans_kb("upi"))
        return True
    if data.startswith("payment_usdt_network:"):
        network = data.split(":", 1)[1]
        cfg = PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {})
        plans = cfg.get("plans", [])
        rows = []
        for plan in plans:
            rows.append([styled_button(f"📦 {_plan_duration(plan.get('hours', 0))} — {plan.get('price', 0)} USDT",
                                       f"payment_plan:usdt:{network}:{plan.get('id')}", "primary")])
        rows.append([styled_button("🔙 NETWORKS", "payment_usdt", "danger")])
        await _replace_callback_with_text(
            q, f"💵 <b>{network.upper()} USD PLANS</b>\n\nPlan choose करो:",
            parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))
        return True
    if data.startswith("payment_plan:"):
        parts = data.split(":")
        if len(parts) < 3:
            await _answer_callback_once(q, "Invalid payment plan.", show_alert=True)
            return True
        _, method, plan_id = parts[:3]
        network = ""
        if method == "usdt" and len(parts) >= 4:
            network, plan_id = parts[2], parts[3]
        plan_key = "usdt_plans" if method == "usdt" else "inr_plans"
        plan_list = (PAYMENT_CONFIG.get("usdt_networks", {}).get(network, {}).get("plans", [])
                     if method == "usdt" and network else PAYMENT_CONFIG.get(plan_key, []))
        plan = next((p for p in plan_list
                     if str(p.get("id")) == plan_id), None)
        if not plan:
            await _answer_callback_once(q, "Plan unavailable.", show_alert=True)
            return True
        if network:
            plan = dict(plan)
            context.user_data["payment_network_for_detail"] = network
        await _show_user_payment_detail(q, context, method, plan)
        return True
    if data == "profile":
        rec = _ensure_user_record(uid)
        await q.edit_message_text(
            f"👤 <b>PROFILE</b>\n\n"
            f"🆔 User ID: <code>{uid}</code>\n"
            f"👋 Name: <b>{html_escape(q.from_user.full_name or 'User')}</b>\n"
            f"🔐 Access: <b>{'Active' if has_access(uid) else 'Inactive'}</b>\n"
            f"⏳ Time left: <b>{format_remaining_time(uid)}</b>\n"
            f"🎁 Successful referrals: <b>{rec.get('referral_count', 0)}</b>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[styled_button("🔙 MENU", "main_menu", "danger")]]))
        return True
    if data in ("refer_earn", "copy_ref_link", "share_ref_link"):
        link = _referral_link(uid)
        if data == "copy_ref_link":
            await _answer_callback_once(q, "✅ Link Copied!", show_alert=False)
        elif data == "share_ref_link":
            share_url = "https://t.me/share/url?url=" + quote(link, safe="") + "&text=" + quote("Join this OTP bot", safe="")
            await _answer_callback_once(q, url=share_url)
        else:
            rec = _ensure_user_record(uid)
            count = rec.get("referral_count", 0)
            share_url = (
                "https://t.me/share/url?url=" + quote(link, safe="")
                + "&text=" + quote("Join this OTP bot", safe=""))
            copy_button = InlineKeyboardButton(
                "📋 COPY MY LINK",
                copy_text=CopyTextButton(link),
                api_kwargs={"style": "primary"})
            share_button = InlineKeyboardButton(
                "📤 SHARE", url=share_url,
                api_kwargs={"style": "primary"})
            await _safe_edit_callback_message(
                q,
                "👥 𝐑ᴇꜰᴇʀ & 𝐄ᴀʀɴ\n\n"
                f"🎁 𝐇ᴀʀ ꜱᴜᴄᴄᴇꜱꜱꜰᴜʟ ʀᴇꜰᴇʀʀᴀʟ ᴘᴇ +{format_referral_reward()} 𝐅𝐑𝐄𝐄 ᴀᴄᴄᴇꜱꜱ!\n\n"
                f"🔗 𝐓ᴜᴍʜᴀʀᴀ 𝐑ᴇꜰᴇʀʀᴀʟ 𝐋ɪɴᴋ:\n{link}\n\n"
                "📌 𝐀ᴄᴄᴇꜱꜱ ᴛᴀʙ ᴍɪʟᴇɢᴀ ᴊᴀʙ ᴅᴜꜱʀᴀ ʙᴀɴᴅᴀ\n"
                " ᴄʜᴀɴɴᴇʟꜱ ᴊᴏɪɴ ᴋᴀʀᴋᴇ ʙᴏᴛ ꜱᴛᴀʀᴛ ᴋᴀʀᴇ.",
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([
                    [copy_button, share_button],
                    [styled_button("🔙 MENU", "main_menu", "danger")],
                ]))
        return True
    return False


async def _menu_callback_impl(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    data = q.data

    if data == "force_verify":
        await force_verify_callback(update, context)
        return

    if data in ("buy_access", "payment_upi", "payment_usdt", "payment_unavailable",
                "payment_back", "refer_earn", "copy_ref_link", "share_ref_link", "profile") \
            or data.startswith(("payment_plan:", "payment_usdt_network:", "payment_no_plans:")):
        await _user_feature_callback(update, context, data)
        return

    if not await _require_access(update, context, edit_target=q.message):
        return

    uid = q.from_user.id

    if data == "main_menu":
        _trigger_recent_otp_refresh()
        _cancel_user_otp_check(uid)
        # Home par jaate hi SMS monitoring turant band karo.
        _stop_user_sms_monitor(uid)
        await _replace_callback_with_text(
            q,
            _bold_text(build_welcome_caption_joined(
                q.from_user.first_name or "User", uid)),
            parse_mode="HTML", reply_markup=connect_inline_kb(uid))
        return

    sess = user_sessions.get(uid)
    if not sess:
        await q.edit_message_text(
            "⚠️ Session expired.\n\nSend /start again.",
            reply_markup=connect_inline_kb())
        return

    if data == "manage_firebase":
        context.user_data["awaiting_url"] = False
        sess["awaiting_fb_add"] = False
        await q.edit_message_text(
            f"🔗 *Manage Firebase*\n\n"
            f"Connected: {len(sess.get('fb_list', []))}/{MAX_FIREBASES}\n"
            f"Choose an action:",
            parse_mode="Markdown", reply_markup=manage_fb_kb(uid))
        return

    if data == "menu_back":
        context.user_data["awaiting_url"] = False
        sess["awaiting_fb_add"] = False
        if not sess.get("fb_list"):
            await q.edit_message_text("Hii 👋\n\nWelcome to Firebase Connector",
                                      reply_markup=connect_inline_kb())
            return
        await q.edit_message_text(
            f"🔗 *Connected Firebase*\n\n"
            f"📊 Total: {len(sess['fb_list'])}/{MAX_FIREBASES}\n\n"
            "Tap a Firebase to fetch online devices.",
            parse_mode="Markdown", reply_markup=manage_fb_kb(uid))
        return

    if data == "add_fb":
        sess["awaiting_fb_add"] = True
        context.user_data["awaiting_url"] = True
        await q.edit_message_text(
            "🔗 *Add Firebase*\n\n"
            "Firebase Realtime Database URL bhejein:\n"
            "`https://your-project-default-rtdb.firebaseio.com`\n\n"
            "Cancel karne ke liye /start bhejein ya 🔙 BACK dabayein.",
            parse_mode="Markdown", reply_markup=manage_fb_kb(uid))
        return

    if data == "scan_active":
        await q.edit_message_text("⏳ Scanning online numbers...")
        await scan_and_show(update, context, edit_target=q.message)
        return

    if data == "search_number":
        sess["awaiting_search"] = True
        await q.edit_message_text(
            "🔍 *SEARCH NUMBER*\n\n"
            "10-digit number bhejo.\n\n"
            "Offline numbers bhi search hote hain.",
            parse_mode="Markdown",
            reply_markup=InlineKeyboardMarkup([
                [styled_button("🔙 BACK", "device_list", "danger")]
            ]))
        return

    if data == "device_list":
        # Stop monitoring when going back to list
        _sub = _SMS_MONITORS.pop(uid, None)
        if _sub:
            _old_subs = _DEVICE_SUBSCRIBERS.get(str(_sub.get("device_id") or ""))
            if _old_subs is not None:
                _old_subs.discard(uid)
        # Return to the same cached page from which the device was opened.
        _cancel_user_otp_check(uid)
        sess["current_device"] = ""
        if not sess.get("devices"):
            await _answer_callback_once(q, "No cached scan. Refreshing...", show_alert=False)
            await scan_and_show(update, context, edit_target=q.message)
            return
        await _show_cached_device_list(q, sess)
        return

    if data.startswith("scan_fb:"):
        try:
            idx = int(data.split(":", 1)[1])
            if idx < 0 or idx >= len(sess.get("fb_list", [])):
                await _answer_callback_once(q, "Invalid Firebase.", show_alert=True)
                return
            await q.edit_message_text("⏳ Scanning this Firebase...")
            await scan_and_show(update, context, edit_target=q.message, fb_idx=idx)
        except Exception as e:
            logger.error(f"scan firebase: {e}")
            await q.edit_message_text("❌ Scan failed. Please try again.")
        return

    if data.startswith("delete_fb:"):
        try:
            idx = int(data.split(":", 1)[1])
            fb_list = sess.get("fb_list", [])
            if idx < 0 or idx >= len(fb_list):
                await _answer_callback_once(q, "Invalid Firebase.", show_alert=True)
                return
            removed = fb_list.pop(idx)
            fb_list = [(url, f"FB{i+1}") for i, (url, _) in enumerate(fb_list)]
            sess["fb_list"] = fb_list
            sess["active_fb_idx"] = min(sess.get("active_fb_idx", 0),
                                          max(0, len(fb_list) - 1))
            sess["devices"] = {}
            await q.edit_message_text(
                f"🗑️ *Firebase Deleted*\n\n"
                f"Removed: `{removed[1]}`\n"
                f"Remaining: {len(fb_list)}/{MAX_FIREBASES}",
                parse_mode="Markdown",
                reply_markup=manage_fb_kb(uid) if fb_list else connect_inline_kb())
        except Exception as e:
            logger.error(f"delete firebase: {e}")
            await q.edit_message_text("❌ Delete failed.")
        return

    if data.startswith("fbnoop:"):
        try:
            idx = int(data.split(":", 1)[1])
            fb_list = sess.get("fb_list", [])
            if 0 <= idx < len(fb_list):
                sess["active_fb_idx"] = idx
                await _answer_callback_once(q, f"Opening {fb_list[idx][1]}...")
                await q.edit_message_text(
                    f"⏳ Scanning {fb_list[idx][1]} for online devices...",
                    parse_mode="Markdown")
                await scan_and_show(update, context, edit_target=q.message, fb_idx=idx)
            else:
                await _answer_callback_once(q, "Invalid Firebase.", show_alert=True)
        except Exception as e:
            logger.error(f"open firebase: {e}")
            await _answer_callback_once(q, "Firebase scan failed.", show_alert=True)
        return

    if data.startswith("devpage_sel:"):
        devices = sess.get("devices", {})
        total_pages = max(1, (len(devices) + DEVICES_PER_PAGE - 1) // DEVICES_PER_PAGE)
        try:
            cur_page = int(data.split(":", 1)[1])
        except ValueError:
            cur_page = 0
        rows = []
        row = []
        for p in range(total_pages):
            label = f"✅ {p+1}" if p == cur_page else str(p+1)
            row.append(styled_button(label, f"devpage:{p}", "primary"))
            if len(row) == 5:
                rows.append(row)
                row = []
        if row:
            rows.append(row)
        rows.append([styled_button("🔙 BACK", "device_list", "danger")])
        await q.edit_message_text(
            f"📄 <b>Page Select karo</b>\n"
            f"<i>Total {total_pages} pages available hai</i>",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(rows))
        return

    if data == "device_page_info":
        await _answer_callback_once(q, f"Page {sess.get('device_page', 0)+1}")
        return

    if data.startswith("devpage:"):
        try:
            page = int(data.split(":", 1)[1])
            devices = sess.get("devices", {})
            items = list(devices.items())
            total_pages = max(1, (len(items) + DEVICES_PER_PAGE - 1) // DEVICES_PER_PAGE)
            if page < 0 or page >= total_pages:
                await _answer_callback_once(q, "Invalid page.", show_alert=True)
                return
            sess["device_page"] = page
            await _show_cached_device_list(q, sess)
        except BadRequest as e:
            if "message is not modified" in str(e).lower():
                logger.debug("device page no-op: %s", e)
                return
            logger.warning("device page BadRequest: %s", e)
            await _answer_callback_once(q, "Page change failed.", show_alert=True)
        except Exception as e:
            logger.error(f"device page: {e}")
            await _answer_callback_once(q, "Page change failed.", show_alert=True)
        return

    if data.startswith("dev:"):
        device_id = data.split(":", 1)[1]
        info = sess.get("devices", {}).get(device_id, {})
        _cancel_user_otp_check(uid)
        await _show_device_view(q, sess, device_id)
        return

    if data.startswith("last5:"):
        device_id = data.split(":", 1)[1]
        info = sess.get("devices", {}).get(device_id, {})
        # Session me device info na mile to device_id se fallback banao
        # (pehle is case me button chupchaap kuch nahi karta tha).
        if not info:
            parsed_tag, parsed_cid = _parse_prefixed(device_id)
            fb_url = _find_fb_url_by_tag(uid, parsed_tag)
            if fb_url:
                info = {
                    "fb_url": fb_url,
                    "fb_tag": parsed_tag,
                    "real_cid": parsed_cid,
                    "phone": "",
                    "online": True,
                    "raw": {},
                }
                sess.setdefault("devices", {})[device_id] = info
            else:
                await _answer_callback_once(
                    q, "Number info nahi mili. REFRESH karke dobara try karo.",
                    show_alert=True)
                return
        fb_url = info.get("fb_url", "")
        real_cid = info.get("real_cid", device_id)
        try:
            pairs = await fetch_last_sms(fb_url, real_cid, limit=5)
        except Exception as exc:
            logger.warning("last5 fetch failed device=%s: %s", device_id, exc)
            pairs = []
        lines = ["📋 <b>LAST 5 SMS</b>\n"]
        for i, (key, msg) in enumerate(pairs[:5], 1):
            body = _extract_msg_body(msg)[:100] or "(no body)"
            sender = _extract_msg_sender(msg)
            lines.append(f"{i}. {html_escape(sender)}: {html_escape(body)}")
        text = "\n".join(lines) if len(lines) > 1 else "📭 Is number par koi SMS nahi mila."
        try:
            await q.edit_message_text(
                text,
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([
                    [styled_button("🔙 BACK", f"dev:{device_id}", "danger")]
                ]))
        except Exception as exc:
            # Message edit fail ho (e.g. purana message) to naya message bhejo
            logger.debug("last5 edit failed, sending new message: %s", exc)
            try:
                await q.message.reply_text(
                    text,
                    parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup([
                        [styled_button("🔙 BACK", f"dev:{device_id}", "danger")]
                    ]))
            except Exception:
                pass
        return

    if data.startswith("monitor:"):
        device_id = data.split(":", 1)[1]
        info = sess.get("devices", {}).get(device_id, {})
        if info:
            await _start_sms_monitor(q, info, device_id)
        else:
            await _answer_callback_once(q, "Number not found.", show_alert=True)
        return

    if data.startswith("stop_monitor:"):
        device_id = data.split(":", 1)[1]
        await _stop_sms_monitor(q, device_id)
        return

    if data.startswith("sms_refresh:") or data.startswith("sms:"):
        device_id = data.split(":", 1)[1]
        info = sess.get("devices", {}).get(device_id, {})
        if not info:
            parsed_tag, parsed_cid = _parse_prefixed(device_id)
            fb_url = _find_fb_url_by_tag(uid, parsed_tag)
            if fb_url:
                info = {
                    "fb_url": fb_url,
                    "fb_tag": parsed_tag,
                    "real_cid": parsed_cid,
                    "phone": "",
                    "online": True,
                    "raw": {},
                }
                sess.setdefault("devices", {})[device_id] = info
            else:
                await _answer_callback_once(q, "Device not found. Please REFRESH.", show_alert=True)
                return
        if data.startswith("sms_refresh:"):
            sess.setdefault("sms_last_updated", {})[device_id] = datetime.now().strftime("%H:%M")
        updated_at = sess.get("sms_last_updated", {}).get(device_id)
        _cancel_user_otp_check(uid)
        task = asyncio.create_task(
            _show_sms_safe(q, info, device_id, updated_at=updated_at))
        _OTP_CHECK_TASKS[uid] = task

        def _clear_finished_otp_task(done_task):
            if _OTP_CHECK_TASKS.get(uid) is done_task:
                _OTP_CHECK_TASKS.pop(uid, None)

        task.add_done_callback(_clear_finished_otp_task)
        return


async def admin_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await _run_button_with_indicator(
        update, context, _admin_callback_impl)


async def menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await _run_button_with_indicator(
        update, context, _menu_callback_impl)


# ============================================================
# SCAN HELPER
# ============================================================
async def _prefetch_scan_snapshots(fb_list):
    """Fetch one clients/devices snapshot per Firebase for a scan."""
    semaphore = asyncio.Semaphore(20)

    async def _one(url):
        async with semaphore:
            session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=FB_REQUEST_TIMEOUT))
            try:
                return await _try_fetch_clients(session, url)
            finally:
                await session.close()

    results = await asyncio.gather(
        *(_one(url) for url, _ in fb_list), return_exceptions=True)
    return {url: result for (url, _), result in zip(fb_list, results)
            if isinstance(result, tuple)}


async def scan_and_show(update, context, edit_target=None, fb_idx=None):
    uid = update.effective_user.id
    sess = user_sessions.get(uid)
    if not sess or not sess.get("fb_list"):
        if edit_target:
            await edit_target.edit_text("⚠️ No Firebase connected. Send /start.")
        return
    if fb_idx is not None:
        sess["active_fb_idx"] = fb_idx
    prefetched = sess.pop("prefetched", {})
    if not prefetched:
        prefetched = await _prefetch_scan_snapshots(sess["fb_list"])
    devices_task = fetch_devices_all_firebases(
        sess["fb_list"], only_online=True, max_per_fb=150,
        prefetched=prefetched)
    counts_task = fetch_counts_all_firebases(
        sess["fb_list"], prefetched=prefetched)
    devices, (online_count, offline_count, per_fb) = await asyncio.gather(
        devices_task, counts_task)
    # Keep the refreshed board consistent with GET NUMBER: only numbers
    # whose latest valid OTP is no more than the configured window old are shown.
    devices = await _filter_devices_with_recent_otp(
        devices, hours=RECENT_OTP_HOURS)
    online_count = len(devices)
    total_count = online_count + offline_count
    sess["devices"] = devices
    sess["mode"] = "online"
    sess["device_page"] = 0
    sess["online_count"] = online_count
    sess["offline_count"] = offline_count
    sess["total_count"] = total_count
    import datetime
    sync_time = datetime.datetime.now().strftime("%H:%M:%S")
    text = (f"📞 *NUMBERS INFO*\n"
            f"🟢  LIVE » {online_count} NUMBERS ⚡\n"
            f"🔴  SKIPPED » {offline_count} offline\n"
            f"🕒 SYNC » {sync_time}\n"
            f"──────────────────\n"
            f"👉 Sirf ⚡ numbers — inhi se OTP 100% aata hai.")
    markup = (device_list_kb(devices, mode="online", page=0)
              if devices else firebase_connected_kb(uid))
    if edit_target:
        await edit_target.edit_text(text, parse_mode="Markdown", reply_markup=markup)
    else:
        await update.effective_message.reply_text(
            text, parse_mode="Markdown", reply_markup=markup)


# ============================================================
# MAINTENANCE LOOP
# ============================================================
async def _maintenance_loop(bot):
    loop_count = 0
    while True:
        try:
            await asyncio.sleep(ACCESS_CHECK_INTERVAL)
            loop_count += 1
            if loop_count % max(1, CLEANUP_INTERVAL // ACCESS_CHECK_INTERVAL) == 0:
                gc.collect()
            for uid, task in list(admin_panel_live_tasks.items()):
                if task.done():
                    admin_panel_live_tasks.pop(uid, None)

            now = time.time()
            # Only check users with active monitors or access expiring soon.
            # Checking thousands of users sequentially was blocking the event loop.
            candidates = set()
            for uid_str, rec in REFERRAL_DB.items():
                if uid_str.startswith("__"):
                    continue
                try:
                    uid = int(uid_str)
                except ValueError:
                    continue
                exp = float(rec.get("access_expires_at", 0) or 0)
                # Only users whose access expires within 10 minutes or already expired recently
                if 0 < exp - now <= 600 or (exp > 0 and exp < now and now - exp < 300):
                    candidates.add(uid)
            for uid in list(candidates):
                if uid in ADMIN_IDS:
                    continue
                await _refresh_shared_user_record(uid)
                rec = _ensure_user_record(uid)
                expiry_at = float(rec.get("access_expires_at", 0.0) or 0.0)
                remaining = expiry_at - now
                if expiry_at > 0 and remaining <= 0 and not rec.get("expired_notified", False):
                    rec["expired_notified"] = True
                    _save_referral_db()
                    asyncio.create_task(
                        _send_access_expiry_notice(bot, uid, warning=False))
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error(f"maintenance: {e}")


# ============================================================
# SHUTDOWN
# ============================================================
async def _post_stop(app):
    for task in list(admin_panel_live_tasks.values()):
        if not task.done():
            task.cancel()
    if admin_panel_live_tasks:
        await asyncio.gather(*admin_panel_live_tasks.values(), return_exceptions=True)
    admin_panel_live_tasks.clear()


async def _channel_member_update(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Immediately restrict a user when Telegram reports that they left a required channel."""
    event = update.chat_member
    if event is None:
        return
    channel_username = (getattr(event.chat, "username", None) or "").lower()
    if not any(str(item.get("id", "")).lstrip("@").lower() == channel_username
               for item in REQUIRED_CHANNELS):
        return
    member = event.new_chat_member
    uid = member.user.id
    _MEMBERSHIP_CACHE.pop(uid, None)
    if uid in ADMIN_IDS or _is_member_status(member):
        return
    # Check all channels so the prompt omits any channels the user still follows.
    unjoined = await get_unjoined_channels(context.bot, uid)
    if not unjoined:
        return
    user_access_state[uid] = False
    verified_access_users.discard(uid)
    try:
        await context.bot.send_message(
            chat_id=uid,
            text=_bold_blockquote(
                "⚠️ 𝗔𝗖𝗖𝗘𝗦𝗦 𝗥𝗘𝗦𝗧𝗥𝗜𝗖𝗧𝗘𝗗\n\n"
                "📌 𝗬𝗼𝘂 𝗹𝗲𝗳𝘁 𝗮 𝗿𝗲𝗾𝘂𝗶𝗿𝗲𝗱 𝗰𝗵𝗮𝗻𝗻𝗲𝗹.\n\n"
                "🔗 𝗝𝗼𝗶𝗻 𝘁𝗵𝗲 𝗺𝗶𝘀𝘀𝗶𝗻𝗴 𝗰𝗵𝗮𝗻𝗻𝗲𝗹(𝘀), 𝘁𝗵𝗲𝗻 𝘁𝗮𝗽 𝗖𝗛𝗘𝗖𝗞 𝗠𝗘𝗠𝗕𝗘𝗥𝗦𝗛𝗜𝗣."),
            parse_mode="HTML",
            reply_markup=build_dynamic_force_join_keyboard(unjoined))
    except Exception as exc:
        logger.info("could not send immediate rejoin prompt uid=%s: %s", uid, exc)

    referrer_id = await check_referred_user_left(uid)


async def _telegram_error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    error = context.error
    if isinstance(error, BadRequest):
        msg = str(error).lower()
        if "message is not modified" in msg:
            logger.debug("ignored no-op Telegram message edit")
            return
        if "query is too old" in msg or "query id is invalid" in msg:
            logger.debug("ignored expired callback query")
            return
        if "there is no text in the message to edit" in msg:
            logger.debug("ignored edit on non-text message")
            return
        if "message to edit not found" in msg:
            logger.debug("ignored edit on deleted message")
            return
    if "conflict" in str(error).lower() and "getupdates" in str(error).lower():
        logger.warning("Conflict: another bot instance is running. Stop the other instance.")
        return
    logger.error(
        "telegram handler error update=%s: %s",
        type(update).__name__, error,
        exc_info=(type(error), error, error.__traceback__) if error else None)


# ============================================================
# MAIN
# ============================================================
def main():
    global bot_instance, _INSTANCE_LOCK_HANDLE
    # Telegram permits only one getUpdates consumer per bot token.  A stale
    # auto-restart or a second console session otherwise causes Conflict and
    # makes buttons appear intermittently unresponsive.
    try:
        import fcntl
        lock_path = os.getenv("BOT_INSTANCE_LOCK_FILE", "/tmp/era_x_otp_bot.lock")
        _INSTANCE_LOCK_HANDLE = open(lock_path, "w", encoding="utf-8")
        fcntl.flock(_INSTANCE_LOCK_HANDLE.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, OSError) as exc:
        print(f"Another bot instance is already running; exiting safely: {exc}")
        return
    print("=" * 60)
    print("  Firebase Connector — OTP Bot FINAL")
    print(f"  Max Firebases: {MAX_FIREBASES}")
    print(f"  Global FBs: {len(global_fb_list)}")
    print(f"  Force-join: {len(REQUIRED_CHANNELS)}")
    print(f"  Referral: 1 refer = {format_referral_reward()}")
    print("=" * 60)

    custom_bot = CustomEmojiBot(
        token=BOT_TOKEN,
        request=HTTPXRequest(
            connection_pool_size=256, connect_timeout=30, read_timeout=30,
            write_timeout=30, pool_timeout=30,
        ),
        get_updates_request=HTTPXRequest(
            connection_pool_size=1, connect_timeout=30, read_timeout=35,
            write_timeout=30, pool_timeout=30,
        ),
    )
    # A long Firebase scan or /start refresh must not serialize every other
    # user's callback behind it. PTB bounds the concurrent update workers;
    # 32 workers keep ~500 simultaneous users balanced without exhausting
    # sockets (Telegram pool is 256; Firebase calls are semaphore-bounded).
    app = Application.builder().bot(custom_bot).concurrent_updates(32).build()
    bot_instance = app.bot

    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("admin", admin_cmd))
    app.add_handler(ChatMemberHandler(
        _channel_member_update, ChatMemberHandler.CHAT_MEMBER))
    app.add_handler(CallbackQueryHandler(
        admin_callback,
        pattern=r"^admin_(back|stats|channels|add_channel|add_firebase|bulk_add_firebase|manage_fb|broadcast|toggle_maintenance|toggle_usdt|toggle_upi|usd_toggle_network:.+|payment_edit_plan:.+|remove_channel:\d+|fb_refresh:\d+(:\d+)?|fb_delete:\d+(:\d+)?|fb_delete_ok:\d+(:\d+)?|fb_delete_cancel(:\d+)?|fb_info:\d+|fb_page:\d+|fb_page_info|gift_access|gift_single|gift_all|referral_reward|adjust_time|ban_user|user_detail|apply_ban:\d+:(?:ban|unban)|payment_settings|inr_pricing|usd_pricing|usd_network:.+|usd_settings:.+|usd_wallet:.+|usd_qr:.+|payment_add_plan:.+|payment_delete_plan:.+|payment_set_upi|payment_set_upi_qr|payment_set_usdt|payment_set_usdt_qr|upi_manager|upi_add|upi_noop:.+|upi_default:.+|upi_delete:.+|pending_payments|payment_view:.+|payment_approve:.+|payment_reject:.+)$"))
    app.add_handler(CallbackQueryHandler(generate_number_callback,
                                          pattern=r"^(generate_number|change_number)$"))
    app.add_handler(CallbackQueryHandler(
        menu_callback,
        pattern=r"^(device_list|menu_back|main_menu|buy_access|search_number|last5:|monitor:|stop_monitor:|payment_upi|payment_usdt|payment_usdt_network:.+|payment_plan:.+|payment_no_plans:.+|payment_unavailable|payment_back|add_fb|device_page_info|devpage_sel:\d+|refer_earn|copy_ref_link|share_ref_link|profile|dev:.+|sms_refresh:.+|sms:.+|force_verify|scan_active|scan_fb:\d+|delete_fb:\d+|fbnoop:\d+|devpage:\d+|manage_firebase)$"))
    app.add_handler(MessageHandler(
        filters.PHOTO & filters.ChatType.PRIVATE,
        payment_screenshot_handler))
    app.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
        text_router))
    app.add_error_handler(_telegram_error_handler)

    async def _post_init(application):
        global bot_instance, BOT_USERNAME, _SHARED_HTTP_SESSION
        bot_instance = application.bot
        _SHARED_HTTP_SESSION = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=SHARED_DATA_TIMEOUT),
            connector=aiohttp.TCPConnector(limit=128, ttl_dns_cache=300))
        try:
            me = await application.bot.get_me()
            BOT_USERNAME = me.username or "YourBot"
            logger.info("Bot username cached: @%s", BOT_USERNAME)
        except Exception as exc:
            logger.warning("could not cache bot username: %s", exc)
            BOT_USERNAME = "YourBot"
        await _refresh_required_channel_titles(application.bot)
        await _sync_shared_store_on_startup()
        await _sync_shared_payment_config()
        application.bot_data["maintenance_task"] = asyncio.create_task(
            _maintenance_loop(application.bot))
        application.bot_data["device_refresh_task"] = asyncio.create_task(
            _global_device_refresh_loop())
        application.bot_data["direct_group_forward_task"] = asyncio.create_task(
            _direct_firebase_group_forward_loop())
        application.bot_data["shared_config_refresh_task"] = asyncio.create_task(
            _shared_config_refresh_loop())

    async def _post_stop_with_cleanup(application):
        task = application.bot_data.pop("maintenance_task", None)
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        task = application.bot_data.pop("device_refresh_task", None)
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        task = application.bot_data.pop("direct_group_forward_task", None)
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        task = application.bot_data.pop("shared_config_refresh_task", None)
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await _post_stop(application)
        global _SHARED_HTTP_SESSION
        if _SHARED_HTTP_SESSION is not None and not _SHARED_HTTP_SESSION.closed:
            await _SHARED_HTTP_SESSION.close()
        _SHARED_HTTP_SESSION = None

    app.post_init = _post_init
    app.post_shutdown = _post_stop_with_cleanup
    print("Bot running...")
    # Python 3.14 no longer creates a default event loop implicitly in the
    # main thread.  python-telegram-bot's synchronous run_polling() expects a
    # current loop, so create and register one explicitly before starting it.
    polling_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(polling_loop)
    try:
        app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)
    finally:
        # run_polling() normally closes its loop; clear the thread-local loop
        # as well so a later restart does not reuse a closed event loop.
        try:
            if not polling_loop.is_closed():
                polling_loop.close()
        finally:
            asyncio.set_event_loop(None)


if __name__ == "__main__":
    main()
