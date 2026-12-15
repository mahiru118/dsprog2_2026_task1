import flet as ft
import requests

AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"


def get_json(url):
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


def weather_icon(weather):
    """天気に応じたアイコンを返す"""
    if "雨" in weather:
        return ft.Icons.WATER_DROP
    elif "雪" in weather:
        return ft.Icons.AC_UNIT
    elif "晴" in weather:
        return ft.Icons.WB_SUNNY
    elif "くもり" in weather or "曇" in weather:
        return ft.Icons.CLOUD
    return ft.Icons.WB_CLOUDY


def get_temperature_by_date(data):
    """気象庁の気温予報を日付別に整理する（代表地点の値）。"""
    temperatures = {}

    # 週間予報には日別の最低・最高気温がある
    if len(data) > 1:
        for series in data[1].get("timeSeries", []):
            times = series.get("timeDefines", [])
            for area in series.get("areas", [])[:1]:
                for key, label in (("tempsMin", "min"), ("tempsMax", "max")):
                    for time, value in zip(times, area.get(key, [])):
                        if value not in (None, ""):
                            temperatures.setdefault(time[:10], {})[label] = value

    # 短期予報の気温は時刻ごとの値なので、最高・最低とは呼ばない
    for series in data[0].get("timeSeries", []):
        times = series.get("timeDefines", [])
        for area in series.get("areas", [])[:1]:
            for time, value in zip(times, area.get("temps", [])):
                if value not in (None, ""):
                    day = temperatures.setdefault(time[:10], {})
                    day.setdefault("hourly", []).append((time[11:16], value))

    return temperatures


def temperature_text(info):
    """気温がない場合も安全に表示する。"""
    if not info:
        return "気温：データなし"
    low, high = info.get("min"), info.get("max")
    if low is not None or high is not None:
        parts = []
        if low is not None:
            parts.append(f"最低 {low}℃")
        if high is not None:
            parts.append(f"最高 {high}℃")
        return "  /  ".join(parts)
    hourly = info.get("hourly", [])
    if hourly:
        return "予想気温：" + " / ".join(f"{hour} {value}℃" for hour, value in hourly)
    return "気温：データなし"


def main(page: ft.Page):

    page.title = "天気予報アプリ"
    page.bgcolor = "#F3F8FF"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    # 地域データ
    area_data = {}

    # タイトル
    header = ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        ft.Icon(
                            ft.Icons.WB_SUNNY,
                            size=35,
                            color="#FFFFFF",
                        ),
                        ft.Text(
                            "天気予報",
                            size=28,
                            weight=ft.FontWeight.BOLD,
                            color="#FFFFFF",
                        ),
                    ]
                ),
                ft.Text(
                    "地域を選んで天気をチェック",
                    size=14,
                    color="#FFFFFF",
                ),
            ],
            spacing=10,
        ),
        bgcolor="#4285F4",
        padding=25,
        border_radius=20,
    )

    # 地域選択
    area_dropdown = ft.Dropdown(
        label="地域を選択",
        hint_text="都道府県・地域を選んでください",
        options=[],
        border_radius=12,
        expand=True,
    )

    # ステータス
    status = ft.Text(
        "地域情報を読み込み中...",
        size=13,
        color="#607D8B",
    )

    # 天気予報のタイトル
    forecast_title = ft.Text(
        "地域を選択してください",
        size=20,
        weight=ft.FontWeight.BOLD,
        color="#263238",
    )

    # 天気予報のカードを表示する場所
    forecast_list = ft.Column(
        spacing=12,
    )

    def show_forecast(e):
        """選択した地域の天気予報を表示"""

        area_code = area_dropdown.value

        if not area_code:
            status.value = "先に地域を選択してください"
            page.update()
            return

        area_name = area_data[area_code]

        forecast_title.value = f"{area_name}の天気予報"
        forecast_list.controls.clear()
        status.value = "天気予報を取得中..."
        page.update()

        try:
            url = FORECAST_URL.format(area_code)
            data = get_json(url)

            series = data[0]["timeSeries"][0]
            times = series["timeDefines"]
            areas = series["areas"]
            temperatures = get_temperature_by_date(data)

            for area in areas:

                name = area["area"]["name"]
                weathers = area.get("weathers", [])

                # 地方名
                forecast_list.controls.append(
                    ft.Text(
                        name,
                        size=18,
                        weight=ft.FontWeight.BOLD,
                        color="#37474F",
                    )
                )

                for i, weather in enumerate(weathers):

                    if i >= len(times):
                        break

                    date = times[i][:10]
                    weather = weather.strip()

                    # 天気カード
                    card = ft.Container(
                        content=ft.Row(
                            [
                                ft.Icon(
                                    weather_icon(weather),
                                    size=38,
                                    color="#4285F4",
                                ),
                                ft.Column(
                                    [
                                        ft.Text(
                                            date,
                                            size=13,
                                            color="#607D8B",
                                        ),
                                        ft.Text(
                                            weather,
                                            size=15,
                                            weight=ft.FontWeight.BOLD,
                                            color="#263238",
                                        ),
                                        ft.Text(
                                            temperature_text(temperatures.get(date)),
                                            size=13,
                                            color="#E26D47",
                                        ),
                                    ],
                                    spacing=5,
                                    expand=True,
                                ),
                            ],
                            spacing=15,
                        ),
                        padding=18,
                        bgcolor="#FFFFFF",
                        border_radius=15,
                    )

                    forecast_list.controls.append(card)

            status.value = "天気予報を更新しました"

        except (
            requests.RequestException,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
        ) as error:
            status.value = f"取得に失敗しました：{error}"

        page.update()

    # 天気予報を見るボタン
    search_button = ft.Button(
        content="天気予報を見る",
        icon=ft.Icons.SEARCH,
        on_click=show_forecast,
        style=ft.ButtonStyle(
            bgcolor="#4285F4",
            color="#FFFFFF",
            padding=18,
        ),
    )

    # 地域選択エリア
    selection_card = ft.Container(
        content=ft.Column(
            [
                ft.Text(
                    "地域を選ぶ",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                ),
                area_dropdown,
                search_button,
            ],
            spacing=15,
        ),
        padding=20,
        bgcolor="#FFFFFF",
        border_radius=18,
    )

    # 画面全体
    page.add(
        header,
        ft.Container(height=10),
        selection_card,
        status,
        ft.Container(height=10),
        forecast_title,
        forecast_list,
    )

    # 地域一覧を読み込む
    try:
        data = get_json(AREA_URL)

        offices = data["offices"]

        for code, info in offices.items():
            area_data[code] = info["name"]

            area_dropdown.options.append(
                ft.DropdownOption(
                    key=code,
                    text=info["name"],
                )
            )

        status.value = "地域を選択してください"

    except (requests.RequestException, ValueError, KeyError, TypeError) as error:
        status.value = f"地域情報の取得に失敗しました：{error}"

    page.update()


ft.run(main)