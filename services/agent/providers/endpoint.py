"""Validate the configurable OpenAI-style base URL and scope stored keys to one server."""
import ipaddress
import re
from urllib.parse import urlsplit


DEEPSEEK_URL = 'https://api.deepseek.com'
PRIVATE_SUFFIXES = ('.local', '.lan', '.home', '.internal', '.home.arpa')


def private_host(host):
    """Hosts where plain HTTP stays on this machine or the user's own network."""
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        return '.' not in host or host.endswith(PRIVATE_SUFFIXES)


def normalize_base_url(value):
    value = value.strip()
    if not value:
        return DEEPSEEK_URL
    if not value.isascii() or re.search(r'[\s\\]', value):
        raise ValueError('模型地址只能包含英文、数字和常用符号，中间不要有空格。')
    try:
        parsed = urlsplit(value)
        host, port = parsed.hostname, parsed.port
    except ValueError:
        raise ValueError('模型地址格式不正确，请检查后重试。') from None
    if parsed.scheme not in ('http', 'https') or not host:
        raise ValueError('模型地址需要以 https:// 或 http:// 开头。')
    if '@' in parsed.netloc or '?' in value or '#' in value:
        raise ValueError('模型地址里不要包含账号、密钥或 ? # 参数，密钥请填在 API Key 一栏。')
    if parsed.scheme == 'http' and not private_host(host):
        raise ValueError('公网模型地址需要使用 https://，本机或局域网地址可以用 http://。')
    netloc = f'[{host}]' if ':' in host else host
    if port is not None and port != {'http': 80, 'https': 443}[parsed.scheme]:
        netloc += f':{port}'
    path = re.sub(r'/chat/completions$', '', parsed.path.rstrip('/')).rstrip('/')
    return f'{parsed.scheme}://{netloc}{path}'


def origin(base_url):
    parsed = urlsplit(base_url)
    return f'{parsed.scheme}://{parsed.netloc}'


def is_deepseek(base_url):
    return origin(base_url) == DEEPSEEK_URL


def credential_name(base_url):
    """Every server keeps its own key, so changing the address never reuses another server's key."""
    return 'deepseek.api_key' if is_deepseek(base_url) else 'llm.api_key:' + origin(base_url)
