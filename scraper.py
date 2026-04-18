import requests
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

TARGETS = [
    {
        "city": "Alger",
        "url": "https://algeria.blsspainvisa.com/algiers/",
    },
    {
        "city": "Oran",
        "url": "https://algeria.blsspainvisa.com/oran/",
    }
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

APPOINTMENT_KEYWORDS = [
    "appointment", "rendez-vous", "créneau", "available", "disponible",
    "book", "réserver", "slot", "date"
]

NO_SLOT_KEYWORDS = [
    "no appointment", "aucun créneau", "pas de rendez-vous",
    "not available", "non disponible", "complet", "full"
]


def check_appointments():
    """
    Scrapes BLS pages and returns a list of available slots.
    Each slot: {"city": str, "date": str, "url": str}
    """
    available = []

    for target in TARGETS:
        try:
            resp = requests.get(target["url"], headers=HEADERS, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            text = soup.get_text(separator=" ").lower()

            # Check for no-slot keywords first
            if any(kw in text for kw in NO_SLOT_KEYWORDS):
                logger.info(f"{target['city']}: No slots (no-slot keyword found)")
                continue

            # Look for appointment-related elements
            # BLS uses a booking module — look for date pickers, calendars, or slot divs
            calendar = soup.find_all(
                attrs={"class": lambda c: c and any(
                    k in c.lower() for k in ["calendar", "date", "slot", "appointment", "booking"]
                ) if c else False}
            )

            # Also look for links to booking pages
            booking_links = [
                a["href"] for a in soup.find_all("a", href=True)
                if any(k in a.get_text(strip=True).lower() for k in APPOINTMENT_KEYWORDS)
                or any(k in a["href"].lower() for k in ["book", "appointment", "rdv"])
            ]

            if calendar or booking_links:
                slot_url = booking_links[0] if booking_links else target["url"]
                if not slot_url.startswith("http"):
                    slot_url = "https://algeria.blsspainvisa.com" + slot_url

                available.append({
                    "city": target["city"],
                    "date": "Vérifier maintenant",
                    "url": slot_url
                })
                logger.info(f"{target['city']}: Slot potentially available!")
            else:
                logger.info(f"{target['city']}: No clear slot indicators found")

        except requests.RequestException as e:
            logger.error(f"Error fetching {target['city']}: {e}")

    return available
