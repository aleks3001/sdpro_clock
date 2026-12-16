"""Constants for the SD Pro Smart Weather Clock integration."""

DOMAIN = "sdpro_clock"
CONF_HOST = "host"
DEFAULT_SCAN_INTERVAL = 30
DEFAULT_IMAGE_NAME = "ha_status.jpg"

THEMES: dict[int, str] = {
    0: "Classic",
    1: "Weather",
    2: "Photo",
    3: "Dial",
    4: "Simple",
    5: "Weather forecast",
    6: "Flip Clock",
}

THEME_NAME_TO_ID: dict[str, int] = {name: tid for tid, name in THEMES.items()}
PHOTO_THEME_ID = 2
