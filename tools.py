import json
import re
from datetime import datetime
import pytz

# ──────────────────────────────────────────────
# ツール定義（OpenAI API に渡す JSON スキーマ）
# ──────────────────────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "指定された都市の現在の天気情報を取得します。",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "天気を調べたい都市名（例: 東京、大阪、New York）",
                    }
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "数式を計算して結果を返します。四則演算や累乗などに対応しています。",
            "parameters": {
                "type": "object",
                "properties": {
                    "expression": {
                        "type": "string",
                        "description": "計算したい数式（例: 123 * 456、(10 + 5) / 3、2 ** 10）",
                    }
                },
                "required": ["expression"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": "指定されたタイムゾーンの現在時刻を取得します。",
            "parameters": {
                "type": "object",
                "properties": {
                    "timezone": {
                        "type": "string",
                        "description": "タイムゾーン名（例: Asia/Tokyo、America/New_York、UTC）。省略時はUTC。",
                    }
                },
                "required": [],
            },
        },
    },
]

# ──────────────────────────────────────────────
# 天気情報（モックデータ）
# ──────────────────────────────────────────────

MOCK_WEATHER = {
    "東京": {"condition": "晴れ", "temp": 22, "humidity": 55},
    "tokyo": {"condition": "Sunny", "temp": 22, "humidity": 55},
    "大阪": {"condition": "曇り", "temp": 20, "humidity": 65},
    "osaka": {"condition": "Cloudy", "temp": 20, "humidity": 65},
    "札幌": {"condition": "雪", "temp": -2, "humidity": 80},
    "sapporo": {"condition": "Snowy", "temp": -2, "humidity": 80},
    "福岡": {"condition": "雨", "temp": 18, "humidity": 75},
    "fukuoka": {"condition": "Rainy", "temp": 18, "humidity": 75},
    "new york": {"condition": "Partly Cloudy", "temp": 15, "humidity": 60},
    "london": {"condition": "Rainy", "temp": 12, "humidity": 85},
    "paris": {"condition": "Sunny", "temp": 18, "humidity": 50},
    "sydney": {"condition": "Sunny", "temp": 25, "humidity": 45},
}


def get_weather(city: str) -> dict:
    key = city.lower().strip()
    data = MOCK_WEATHER.get(key)
    if data:
        return {
            "city": city,
            "condition": data["condition"],
            "temperature": f"{data['temp']}°C",
            "humidity": f"{data['humidity']}%",
            "note": "※ モックデータです",
        }
    return {
        "city": city,
        "error": f"「{city}」の天気情報は見つかりませんでした。対応都市: 東京、大阪、札幌、福岡、New York、London、Paris、Sydney",
    }


# ──────────────────────────────────────────────
# 計算
# ──────────────────────────────────────────────

SAFE_PATTERN = re.compile(r"^[\d\s\+\-\*\/\.\(\)\*\*\%]+$")


def calculate(expression: str) -> dict:
    expr = expression.strip()
    if not SAFE_PATTERN.match(expr):
        return {"error": f"安全でない数式です: {expression}"}
    try:
        result = eval(expr, {"__builtins__": {}})  # noqa: S307
        return {"expression": expr, "result": result}
    except Exception as e:
        return {"error": f"計算エラー: {e}"}


# ──────────────────────────────────────────────
# 現在時刻
# ──────────────────────────────────────────────

def get_current_time(timezone: str = "UTC") -> dict:
    tz_name = timezone.strip() if timezone else "UTC"
    try:
        tz = pytz.timezone(tz_name)
        now = datetime.now(tz)
        return {
            "timezone": tz_name,
            "datetime": now.strftime("%Y年%m月%d日 %H:%M:%S"),
            "weekday": ["月", "火", "水", "木", "金", "土", "日"][now.weekday()] + "曜日",
        }
    except pytz.UnknownTimeZoneError:
        return {"error": f"不明なタイムゾーン: {tz_name}。例: Asia/Tokyo、America/New_York、UTC"}


# ──────────────────────────────────────────────
# ディスパッチャ（関数名 → 実行）
# ──────────────────────────────────────────────

def execute_tool(name: str, arguments: str) -> str:
    args = json.loads(arguments)
    if name == "get_weather":
        result = get_weather(**args)
    elif name == "calculate":
        result = calculate(**args)
    elif name == "get_current_time":
        result = get_current_time(**args)
    else:
        result = {"error": f"未知のツール: {name}"}
    return json.dumps(result, ensure_ascii=False)
