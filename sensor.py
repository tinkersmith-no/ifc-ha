from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.event import async_track_time_change
from homeassistant.util import dt as dt_util

from .const import DOMAIN

LANG = {
    "de": {
        "weekdays": ["Montag","Dienstag","Mittwoch","Donnerstag","Freitag","Samstag","Sonntag"],
        "weekdays_short": ["Mon","Die","Mit","Don","Fre","Sam","Son"],
        "months": ["Januar","Februar","März","April","Mai","Juni","Sol","Juli","August","September","Oktober","November","Dezember"],
        "months_short": ["Jan","Feb","Mär","Apr","Mai","Jun","Sol","Jul","Aug","Sep","Okt","Nov","Dez"],
    },
    "en": {
        "weekdays": ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"],
        "weekdays_short": ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],
        "months": ["January","February","March","April","May","June","Sol","July","August","September","October","November","December"],
        "months_short": ["Jan","Feb","Mar","Apr","May","Jun","Sol","Jul","Aug","Sep","Oct","Nov","Dec"],
    },
    "es": {
        "weekdays": ["Lunes","Martes","Miércoles","Jueves","Viernes","Sábado","Domingo"],
        "weekdays_short": ["Lun","Mar","Mié","Jue","Vie","Sáb","Dom"],
        "months": ["Enero","Febrero","Marzo","Abril","Mayo","Junio","Sol","Julio","Agosto","Septiembre","Octubre","Noviembre","Diciembre"],
        "months_short": ["Ene","Feb","Mar","Abr","May","Jun","Sol","Jul","Ago","Sep","Oct","Nov","Dic"],
    },
    "fr": {
        "weekdays": ["Lundi","Mardi","Mercredi","Jeudi","Vendredi","Samedi","Dimanche"],
        "weekdays_short": ["Lun","Mar","Mer","Jeu","Ven","Sam","Dim"],
        "months": ["Janvier","Février","Mars","Avril","Mai","Juin","Sol","Juillet","Août","Septembre","Octobre","Novembre","Décembre"],
        "months_short": ["Janv","Févr","Mars","Avr","Mai","Juin","Sol","Juil","Août","Sept","Oct","Nov","Déc"],
    },
    "nb": {
        "weekdays": ["Mandag","Tirsdag","Onsdag","Torsdag","Fredag","Lørdag","Søndag"],
        "weekdays_short": ["Man","Tir","Ons","Tor","Fre","Lør","Søn"],
        "months": ["Januar","Februar","Mars","April","Mai","Juni","Sol","Juli","August","September","Oktober","November","Desember"],
        "months_short": ["Jan","Feb","Mar","Apr","Mai","Jun","Sol","Jul","Aug","Sep","Okt","Nov","Des"],
    },
    "sv": {
        "weekdays": ["Måndag","Tisdag","Onsdag","Torsdag","Fredag","Lördag","Söndag"],
        "weekdays_short": ["Mån","Tis","Ons","Tor","Fre","Lör","Sön"],
        "months": ["Januari","Februari","Mars","April","Maj","Juni","Sol","Juli","Augusti","September","Oktober","November","December"],
        "months_short": ["Jan","Feb","Mar","Apr","Maj","Jun","Sol","Jul","Aug","Sep","Okt","Nov","Dec"],
    },
}

# Other language codes that should fall back to one of the tables above
LANG_ALIASES = {"nn": "nb", "no": "nb", "se": "sv"}


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None):
    async_add_entities([IFCSensor()], update_before_add=True)


class IFCSensor(SensorEntity):
    _attr_name = "IFC Date"
    _attr_icon = "mdi:calendar-clock"
    _attr_unique_id = f"{DOMAIN}_date"
    _attr_should_poll = False  # we update ourselves at midnight

    def __init__(self):
        self._attr_native_value = None
        self._attr_extra_state_attributes = {}

    async def async_added_to_hass(self):
        async def _midnight(now):
            self.update()
            self.async_write_ha_state()

        # second=0 matters: None means "every second" in async_track_time_change
        self.async_on_remove(
            async_track_time_change(self.hass, _midnight, hour=0, minute=0, second=0)
        )

    def update(self):
        lang_raw = getattr(self.hass.config, "language", None) or "en"
        lang_base = lang_raw.split("-")[0].split("_")[0].lower()
        lang_base = LANG_ALIASES.get(lang_base, lang_base)
        lang = lang_base if lang_base in LANG else "en"

        now = dt_util.now()  # HA's configured timezone, not the container's
        year = now.year
        doy = now.timetuple().tm_yday - 1  # 0-based
        is_leap = (year % 4 == 0 and year % 100 != 0) or year % 400 == 0

        base_attrs = {"year": year, "language": lang, "language_raw": lang_raw}

        # Leap Day: inserted after June 28 (IFC day 168, 0-based) in leap years
        if is_leap:
            if doy == 168:
                self._attr_native_value = f"Leap Day {year}"
                self._attr_extra_state_attributes = {
                    **base_attrs, "is_intercalary": True, "intercalary": "leap_day",
                }
                return
            if doy > 168:
                doy -= 1

        # Year Day: the last day of the year
        if doy >= 364:
            self._attr_native_value = f"Year Day {year}"
            self._attr_extra_state_attributes = {
                **base_attrs, "is_intercalary": True, "intercalary": "year_day",
            }
            return

        month = doy // 28 + 1
        day = doy % 28 + 1
        weekday_index = (day - 1) % 7
        t = LANG[lang]

        self._attr_native_value = (
            f"{year}-{month:02d}-{day:02d} ({t['months_short'][month - 1]} {day:02d} {year})"
        )
        self._attr_extra_state_attributes = {
            **base_attrs,
            "weekday": t["weekdays"][weekday_index],
            "weekday_short": t["weekdays_short"][weekday_index],
            "weekday_number": weekday_index + 1,
            "day": day,
            "month": month,
            "month_name": t["months"][month - 1],
            "month_short": t["months_short"][month - 1],
            "is_intercalary": False,
        }
