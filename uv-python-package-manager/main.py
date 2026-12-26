import requests

CITIES = {
    "London": (51.51, -0.13),
    "Mumbai": (19.08, 72.88),
    "New York": (40.71, -74.01),
}


def current_weather(lat: float, lon: float) -> dict:
    response = requests.get(
        "https://api.open-meteo.com/v1/forecast",
        params={"latitude": lat, "longitude": lon, "current": "temperature_2m,wind_speed_10m"},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()["current"]


def main() -> None:
    for city, (lat, lon) in CITIES.items():
        now = current_weather(lat, lon)
        print(f"{city:<10} {now['temperature_2m']:>5.1f} C   wind {now['wind_speed_10m']:>4.1f} km/h")


if __name__ == "__main__":
    main()
