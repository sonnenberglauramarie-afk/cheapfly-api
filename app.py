"""CheapFly Backend — Flask API for cheapest flights."""

import os
import random
import calendar
from datetime import datetime, timedelta
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

KIWI_API_KEY = os.getenv("KIWI_API_KEY", "")
AMADEUS_KEY = os.getenv("AMADEUS_API_KEY", "")
AMADEUS_SECRET = os.getenv("AMADEUS_API_SECRET", "")

# Initialize Amadeus client
from amadeus_client import AmadeusClient
amadeus = AmadeusClient()

# ── Airport Database ──
AIRPORTS = [
    {"code": "BER", "name": "Berlin Brandenburg", "country": "DE"},
    {"code": "FRA", "name": "Frankfurt am Main", "country": "DE"},
    {"code": "MUC", "name": "München", "country": "DE"},
    {"code": "DUS", "name": "Düsseldorf", "country": "DE"},
    {"code": "HAM", "name": "Hamburg", "country": "DE"},
    {"code": "CGN", "name": "Köln/Bonn", "country": "DE"},
    {"code": "STR", "name": "Stuttgart", "country": "DE"},
    {"code": "NUE", "name": "Nürnberg", "country": "DE"},
    {"code": "HAJ", "name": "Hannover", "country": "DE"},
    {"code": "LEJ", "name": "Leipzig/Halle", "country": "DE"},
    {"code": "DRS", "name": "Dresden", "country": "DE"},
    {"code": "DTM", "name": "Dortmund", "country": "DE"},
    {"code": "PAD", "name": "Paderborn", "country": "DE"},
    {"code": "FMO", "name": "Münster/Osnabrück", "country": "DE"},
    {"code": "BRE", "name": "Bremen", "country": "DE"},
    {"code": "FKB", "name": "Karlsruhe/Baden-Baden", "country": "DE"},
    {"code": "NRN", "name": "Weeze Niederrhein", "country": "DE"},
    {"code": "MMX", "name": "Memmingen", "country": "DE"},
    {"code": "VIE", "name": "Wien", "country": "AT"},
    {"code": "ZRH", "name": "Zürich", "country": "CH"},
    {"code": "BSL", "name": "Basel-Mulhouse", "country": "CH"},
    {"code": "AMS", "name": "Amsterdam Schiphol", "country": "NL"},
    {"code": "CDG", "name": "Paris Charles de Gaulle", "country": "FR"},
    {"code": "ORY", "name": "Paris Orly", "country": "FR"},
    {"code": "LHR", "name": "London Heathrow", "country": "GB"},
    {"code": "STN", "name": "London Stansted", "country": "GB"},
    {"code": "LGW", "name": "London Gatwick", "country": "GB"},
    {"code": "BCN", "name": "Barcelona", "country": "ES"},
    {"code": "MAD", "name": "Madrid", "country": "ES"},
    {"code": "PMI", "name": "Palma de Mallorca", "country": "ES"},
    {"code": "AGP", "name": "Málaga", "country": "ES"},
    {"code": "ALC", "name": "Alicante", "country": "ES"},
    {"code": "FCO", "name": "Rom Fiumicino", "country": "IT"},
    {"code": "MXP", "name": "Mailand Malpensa", "country": "IT"},
    {"code": "NAP", "name": "Neapel", "country": "IT"},
    {"code": "VCE", "name": "Venedig", "country": "IT"},
    {"code": "IST", "name": "Istanbul", "country": "TR"},
    {"code": "AYT", "name": "Antalya", "country": "TR"},
    {"code": "ATH", "name": "Athen", "country": "GR"},
    {"code": "LIS", "name": "Lissabon", "country": "PT"},
    {"code": "OPO", "name": "Porto", "country": "PT"},
    {"code": "CPH", "name": "Kopenhagen", "country": "DK"},
    {"code": "ARN", "name": "Stockholm Arlanda", "country": "SE"},
    {"code": "OSL", "name": "Oslo", "country": "NO"},
    {"code": "HEL", "name": "Helsinki", "country": "FI"},
    {"code": "DUB", "name": "Dublin", "country": "IE"},
    {"code": "WAW", "name": "Warschau", "country": "PL"},
    {"code": "KRK", "name": "Krakau", "country": "PL"},
    {"code": "BUD", "name": "Budapest", "country": "HU"},
    {"code": "PRG", "name": "Prag", "country": "CZ"},
    {"code": "BRU", "name": "Brüssel", "country": "BE"},
    {"code": "ZAG", "name": "Zagreb", "country": "HR"},
    {"code": "SPU", "name": "Split", "country": "HR"},
    {"code": "DBV", "name": "Dubrovnik", "country": "HR"},
    {"code": "SOF", "name": "Sofia", "country": "BG"},
    {"code": "OTP", "name": "Bukarest", "country": "RO"},
    {"code": "RIX", "name": "Riga", "country": "LV"},
    {"code": "TLL", "name": "Tallinn", "country": "EE"},
    {"code": "VNO", "name": "Vilnius", "country": "LT"},
    {"code": "RAK", "name": "Marrakesch", "country": "MA"},
    {"code": "HRG", "name": "Hurghada", "country": "EG"},
    {"code": "SSH", "name": "Sharm el-Sheikh", "country": "EG"},
    {"code": "TFS", "name": "Teneriffa Süd", "country": "ES"},
    {"code": "LPA", "name": "Gran Canaria", "country": "ES"},
    {"code": "FUE", "name": "Fuerteventura", "country": "ES"},
    {"code": "ACE", "name": "Lanzarote", "country": "ES"},
    {"code": "RHO", "name": "Rhodos", "country": "GR"},
    {"code": "HER", "name": "Heraklion Kreta", "country": "GR"},
    {"code": "TIA", "name": "Tirana", "country": "AL"},
    {"code": "BEG", "name": "Belgrad", "country": "RS"},
]

DESTINATIONS = [
    {"city": "Barcelona", "code": "BCN", "country": "Spanien", "flag": "🇪🇸", "min": 19, "max": 89, "airlines": ["Ryanair", "Vueling", "Eurowings"], "h": (2, 3)},
    {"city": "London", "code": "STN", "country": "UK", "flag": "🇬🇧", "min": 15, "max": 99, "airlines": ["Ryanair", "easyJet", "British Airways"], "h": (1, 2)},
    {"city": "Rom", "code": "FCO", "country": "Italien", "flag": "🇮🇹", "min": 22, "max": 95, "airlines": ["Ryanair", "Wizz Air", "ITA Airways"], "h": (2, 3)},
    {"city": "Paris", "code": "CDG", "country": "Frankreich", "flag": "🇫🇷", "min": 29, "max": 110, "airlines": ["easyJet", "Air France", "Eurowings"], "h": (1, 2)},
    {"city": "Palma de Mallorca", "code": "PMI", "country": "Spanien", "flag": "🇪🇸", "min": 19, "max": 79, "airlines": ["Ryanair", "Eurowings", "Condor"], "h": (2, 3)},
    {"city": "Amsterdam", "code": "AMS", "country": "Niederlande", "flag": "🇳🇱", "min": 29, "max": 110, "airlines": ["KLM", "easyJet", "Eurowings"], "h": (1, 2)},
    {"city": "Istanbul", "code": "IST", "country": "Türkei", "flag": "🇹🇷", "min": 39, "max": 149, "airlines": ["Turkish Airlines", "Pegasus", "SunExpress"], "h": (3, 4)},
    {"city": "Athen", "code": "ATH", "country": "Griechenland", "flag": "🇬🇷", "min": 35, "max": 129, "airlines": ["Ryanair", "Aegean", "Wizz Air"], "h": (2, 4)},
    {"city": "Lissabon", "code": "LIS", "country": "Portugal", "flag": "🇵🇹", "min": 35, "max": 139, "airlines": ["Ryanair", "TAP", "Eurowings"], "h": (3, 4)},
    {"city": "Wien", "code": "VIE", "country": "Österreich", "flag": "🇦🇹", "min": 25, "max": 89, "airlines": ["Ryanair", "Austrian", "Eurowings"], "h": (1, 2)},
    {"city": "Kopenhagen", "code": "CPH", "country": "Dänemark", "flag": "🇩🇰", "min": 19, "max": 79, "airlines": ["Ryanair", "easyJet", "SAS"], "h": (1, 2)},
    {"city": "Dublin", "code": "DUB", "country": "Irland", "flag": "🇮🇪", "min": 25, "max": 109, "airlines": ["Ryanair", "Aer Lingus"], "h": (2, 3)},
    {"city": "Warschau", "code": "WAW", "country": "Polen", "flag": "🇵🇱", "min": 15, "max": 59, "airlines": ["Wizz Air", "Ryanair", "LOT"], "h": (1, 2)},
    {"city": "Budapest", "code": "BUD", "country": "Ungarn", "flag": "🇭🇺", "min": 15, "max": 69, "airlines": ["Wizz Air", "Ryanair", "Eurowings"], "h": (1, 2)},
    {"city": "Málaga", "code": "AGP", "country": "Spanien", "flag": "🇪🇸", "min": 25, "max": 99, "airlines": ["Ryanair", "Vueling", "Condor"], "h": (3, 4)},
    {"city": "Marrakesch", "code": "RAK", "country": "Marokko", "flag": "🇲🇦", "min": 29, "max": 119, "airlines": ["Ryanair", "Wizz Air"], "h": (3, 4)},
    {"city": "Prag", "code": "PRG", "country": "Tschechien", "flag": "🇨🇿", "min": 19, "max": 69, "airlines": ["Ryanair", "Eurowings", "Czech Airlines"], "h": (1, 1)},
    {"city": "Stockholm", "code": "ARN", "country": "Schweden", "flag": "🇸🇪", "min": 29, "max": 109, "airlines": ["Ryanair", "SAS", "Norwegian"], "h": (2, 2)},
    {"city": "Antalya", "code": "AYT", "country": "Türkei", "flag": "🇹🇷", "min": 49, "max": 169, "airlines": ["SunExpress", "Corendon", "Pegasus"], "h": (3, 4)},
    {"city": "Teneriffa", "code": "TFS", "country": "Spanien", "flag": "🇪🇸", "min": 59, "max": 179, "airlines": ["Ryanair", "Condor", "TUI fly"], "h": (4, 5)},
    {"city": "Hurghada", "code": "HRG", "country": "Ägypten", "flag": "🇪🇬", "min": 89, "max": 249, "airlines": ["Condor", "Corendon", "SunExpress"], "h": (4, 5)},
    {"city": "Krakau", "code": "KRK", "country": "Polen", "flag": "🇵🇱", "min": 15, "max": 59, "airlines": ["Ryanair", "Wizz Air"], "h": (1, 2)},
    {"city": "Split", "code": "SPU", "country": "Kroatien", "flag": "🇭🇷", "min": 29, "max": 99, "airlines": ["Eurowings", "Croatia Airlines"], "h": (1, 2)},
    {"city": "Dubrovnik", "code": "DBV", "country": "Kroatien", "flag": "🇭🇷", "min": 35, "max": 119, "airlines": ["Eurowings", "Croatia Airlines"], "h": (2, 2)},
    {"city": "Heraklion", "code": "HER", "country": "Griechenland", "flag": "🇬🇷", "min": 39, "max": 139, "airlines": ["Ryanair", "Condor", "Aegean"], "h": (3, 3)},
]

AIRLINE_COLORS = {
    "Ryanair": "#003087", "easyJet": "#FF6600", "Eurowings": "#A6003A",
    "Wizz Air": "#CE0E71", "Lufthansa": "#05164D", "Condor": "#FFCC00",
    "Turkish Airlines": "#CC0000", "Pegasus": "#FFB800", "SunExpress": "#FFCC00",
    "KLM": "#00A1E4", "Air France": "#002157", "British Airways": "#075AAA",
    "Vueling": "#FFD100", "TAP": "#007A33", "SAS": "#000080",
    "Aegean": "#003876", "Austrian": "#E20A17", "ITA Airways": "#003DA5",
    "TUI fly": "#002F5F", "Corendon": "#FF4500", "Norwegian": "#D81939",
    "Aer Lingus": "#006852", "LOT": "#003A70", "Czech Airlines": "#004990",
    "Croatia Airlines": "#003399",
}


def _mock_flight(dest, airport_code, date_str, seed_offset=0):
    """Generate one mock flight."""
    random.seed(hash(f"{airport_code}{dest['code']}{date_str}{seed_offset}") % 2**31)
    price = random.randint(dest["min"], dest["max"])
    airline = random.choice(dest["airlines"])
    dep_h = random.randint(5, 21)
    dep_m = random.choice([0, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
    dur_h = random.randint(*dest["h"])
    dur_m = random.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50])
    arr_h = (dep_h + dur_h + (1 if dep_m + dur_m >= 60 else 0)) % 24
    arr_m = (dep_m + dur_m) % 60
    stops = random.choices([0, 1], weights=[80, 20])[0]
    total_min = dur_h * 60 + dur_m
    return {
        "destination": dest["city"], "destination_code": dest["code"],
        "country": dest["country"], "flag": dest["flag"],
        "price": price, "currency": "EUR", "airline": airline,
        "airline_color": AIRLINE_COLORS.get(airline, "#555"),
        "departure": f"{dep_h:02d}:{dep_m:02d}",
        "arrival": f"{arr_h:02d}:{arr_m:02d}",
        "duration": f"{dur_h}h {dur_m:02d}m", "duration_min": total_min,
        "stops": stops,
        "booking_url": f"https://www.kiwi.com/de/search/tiles/{airport_code}/{dest['code']}/{date_str}"
    }


def get_mock_flights(airport, date_str, to=None, flight_type="oneway",
                     return_date=None, direct_only=False, max_price=None,
                     sort="price", airlines_filter=None):
    flights = []
    dests = DESTINATIONS
    if to:
        dests = [d for d in dests if d["code"] == to.upper()]
        if not dests:
            dests = [{"city": to, "code": to.upper(), "country": "Unbekannt", "flag": "🌍",
                      "min": 29, "max": 199, "airlines": ["Ryanair", "easyJet"], "h": (2, 3)}]

    for dest in dests:
        f = _mock_flight(dest, airport, date_str)
        if flight_type == "roundtrip" and return_date:
            ret = _mock_flight(dest, dest["code"], return_date, seed_offset=1)
            f["return_flight"] = {
                "departure": ret["departure"], "arrival": ret["arrival"],
                "duration": ret["duration"], "airline": ret["airline"],
                "airline_color": ret["airline_color"], "stops": ret["stops"]
            }
            f["price"] = f["price"] + ret["price"]
            f["price_type"] = "roundtrip"
        else:
            f["price_type"] = "oneway"
        flights.append(f)

    if direct_only:
        flights = [f for f in flights if f["stops"] == 0]
    if max_price:
        flights = [f for f in flights if f["price"] <= max_price]
    if airlines_filter:
        al = [a.strip().lower() for a in airlines_filter.split(",")]
        flights = [f for f in flights if f["airline"].lower() in al]

    if sort == "price":
        flights.sort(key=lambda x: x["price"])
    elif sort == "duration":
        flights.sort(key=lambda x: x["duration_min"])
    elif sort == "departure":
        flights.sort(key=lambda x: x["departure"])

    return flights


def get_mock_calendar(airport, month_str, to=None):
    """Generate mock prices per day for a month."""
    try:
        year, month = int(month_str[:4]), int(month_str[5:7])
    except:
        now = datetime.now()
        year, month = now.year, now.month

    days_in_month = calendar.monthrange(year, month)[1]
    prices = {}
    for day in range(1, days_in_month + 1):
        d = datetime(year, month, day)
        date_str = d.strftime("%Y-%m-%d")
        # Weekends are more expensive
        base = random.randint(19, 89)
        if d.weekday() >= 4:  # Fri-Sun
            base = int(base * 1.4)
        prices[date_str] = base

    return {"prices": prices, "airport": airport, "month": month_str,
            "destination": to or "anywhere", "currency": "EUR"}


def get_mock_weekends(airport, weeks=4):
    """Generate mock weekend trip suggestions."""
    trips = []
    now = datetime.now()
    # Find next Friday
    days_until_fri = (4 - now.weekday()) % 7
    if days_until_fri == 0 and now.hour >= 12:
        days_until_fri = 7
    next_fri = now + timedelta(days=days_until_fri)

    popular = random.sample(DESTINATIONS, min(6, len(DESTINATIONS)))
    for week in range(weeks):
        fri = next_fri + timedelta(weeks=week)
        sun = fri + timedelta(days=2)
        dest = popular[week % len(popular)]
        random.seed(hash(f"{airport}{dest['code']}{fri.strftime('%Y-%m-%d')}wknd") % 2**31)
        outbound_price = random.randint(dest["min"], dest["max"])
        return_price = random.randint(dest["min"], dest["max"])
        trips.append({
            "destination": dest["city"], "destination_code": dest["code"],
            "country": dest["country"], "flag": dest["flag"],
            "friday": fri.strftime("%Y-%m-%d"), "sunday": sun.strftime("%Y-%m-%d"),
            "friday_display": fri.strftime("%d.%m."),
            "sunday_display": sun.strftime("%d.%m."),
            "outbound_price": outbound_price, "return_price": return_price,
            "total_price": outbound_price + return_price, "currency": "EUR",
            "outbound_airline": random.choice(dest["airlines"]),
            "return_airline": random.choice(dest["airlines"]),
            "booking_url": f"https://www.kiwi.com/de/search/tiles/{airport}/{dest['code']}/{fri.strftime('%d/%m/%Y')}/{sun.strftime('%d/%m/%Y')}"
        })

    trips.sort(key=lambda x: x["total_price"])
    return trips


# ── API Endpoints ──

@app.route("/api/flights")
def flights():
    airport = request.args.get("from", "BER").upper().strip()
    to = request.args.get("to", "").upper().strip() or None
    date_str = request.args.get("date", "")
    return_date = request.args.get("return_date", "") or None
    flight_type = request.args.get("type", "oneway")
    direct_only = request.args.get("direct_only", "false").lower() == "true"
    max_price = request.args.get("max_price", type=int)
    sort = request.args.get("sort", "price")
    airlines = request.args.get("airlines", "") or None
    limit = min(int(request.args.get("limit", 25)), 50)

    if not date_str:
        date_str = datetime.now().strftime("%Y-%m-%d")
    if not airport or len(airport) < 3:
        return jsonify({"error": "Ungültiger Flughafencode", "flights": []}), 400

    # Try Amadeus first, fall back to mock
    source = "mock"
    flight_list = None

    if amadeus.is_configured and to:
        print(f"[Amadeus] Searching {airport} → {to} on {date_str}...")
        live_flights = amadeus.search_flights(
            origin=airport, destination=to, date=date_str,
            return_date=return_date if flight_type == "roundtrip" else None,
            nonstop=direct_only, max_results=limit
        )
        if live_flights:
            flight_list = live_flights
            source = "live"
            print(f"[Amadeus] Found {len(flight_list)} flights")
            # Apply filters
            if max_price:
                flight_list = [f for f in flight_list if f["price"] <= max_price]
            if airlines:
                al = [a.strip().lower() for a in airlines.split(",")]
                flight_list = [f for f in flight_list if f["airline"].lower() in al]
        else:
            print("[Amadeus] No results, falling back to mock")

    if flight_list is None:
        flight_list = get_mock_flights(airport, date_str, to=to, flight_type=flight_type,
                                       return_date=return_date, direct_only=direct_only,
                                       max_price=max_price, sort=sort, airlines_filter=airlines)

    # Sort
    if sort == "price":
        flight_list.sort(key=lambda x: x["price"])
    elif sort == "duration":
        flight_list.sort(key=lambda x: x.get("duration_min", 0))
    elif sort == "departure":
        flight_list.sort(key=lambda x: x.get("departure", ""))

    return jsonify({
        "flights": flight_list[:limit], "source": source,
        "airport": airport, "date": date_str,
        "type": flight_type, "count": len(flight_list[:limit])
    })


@app.route("/api/flights/calendar")
def flights_calendar():
    airport = request.args.get("from", "BER").upper().strip()
    to = request.args.get("to", "").upper().strip() or None
    month = request.args.get("month", "")
    if not month:
        month = datetime.now().strftime("%Y-%m")
    # Try Amadeus cheapest dates first
    if amadeus.is_configured and to:
        prices = amadeus.search_cheapest_dates(airport, to, month)
        if prices:
            return jsonify({"prices": prices, "airport": airport, "month": month,
                          "destination": to, "currency": "EUR", "source": "live"})

    return jsonify(get_mock_calendar(airport, month, to))


@app.route("/api/flights/weekend")
def flights_weekend():
    airport = request.args.get("from", "BER").upper().strip()
    weeks = min(int(request.args.get("weeks", 6)), 12)

    # Build list of upcoming weekends (Fri-Sun)
    now = datetime.now()
    days_until_fri = (4 - now.weekday()) % 7
    if days_until_fri == 0 and now.hour >= 12:
        days_until_fri = 7
    next_fri = now + timedelta(days=days_until_fri)

    CITY_NAMES = {
        "BCN": "Barcelona", "MAD": "Madrid", "PMI": "Palma de Mallorca", "AGP": "Málaga",
        "ALC": "Alicante", "TFS": "Teneriffa", "LPA": "Gran Canaria",
        "LHR": "London", "STN": "London", "LGW": "London",
        "FCO": "Rom", "MXP": "Mailand", "NAP": "Neapel", "VCE": "Venedig",
        "CDG": "Paris", "ORY": "Paris", "AMS": "Amsterdam",
        "IST": "Istanbul", "AYT": "Antalya", "ATH": "Athen",
        "LIS": "Lissabon", "OPO": "Porto", "VIE": "Wien",
        "CPH": "Kopenhagen", "ARN": "Stockholm", "OSL": "Oslo",
        "HEL": "Helsinki", "DUB": "Dublin", "WAW": "Warschau",
        "KRK": "Krakau", "BUD": "Budapest", "PRG": "Prag",
        "BRU": "Brüssel", "ZRH": "Zürich", "SPU": "Split",
        "DBV": "Dubrovnik", "RAK": "Marrakesch", "HRG": "Hurghada",
        "HER": "Heraklion", "RHO": "Rhodos", "SOF": "Sofia",
        "EDI": "Edinburgh", "VLC": "Valencia", "OPO": "Porto",
    }
    COUNTRY_FLAGS = {
        "BCN": "🇪🇸", "MAD": "🇪🇸", "PMI": "🇪🇸", "AGP": "🇪🇸", "ALC": "🇪🇸",
        "TFS": "🇪🇸", "LPA": "🇪🇸", "SVQ": "🇪🇸", "VLC": "🇪🇸",
        "LHR": "🇬🇧", "STN": "🇬🇧", "LGW": "🇬🇧", "EDI": "🇬🇧", "MAN": "🇬🇧",
        "FCO": "🇮🇹", "MXP": "🇮🇹", "NAP": "🇮🇹", "VCE": "🇮🇹",
        "CDG": "🇫🇷", "ORY": "🇫🇷", "AMS": "🇳🇱", "IST": "🇹🇷", "AYT": "🇹🇷",
        "ATH": "🇬🇷", "HER": "🇬🇷", "RHO": "🇬🇷",
        "LIS": "🇵🇹", "OPO": "🇵🇹", "VIE": "🇦🇹", "CPH": "🇩🇰",
        "ARN": "🇸🇪", "OSL": "🇳🇴", "HEL": "🇫🇮", "DUB": "🇮🇪",
        "WAW": "🇵🇱", "KRK": "🇵🇱", "BUD": "🇭🇺", "PRG": "🇨🇿",
        "BRU": "🇧🇪", "ZRH": "🇨🇭", "SPU": "🇭🇷", "DBV": "🇭🇷",
        "RAK": "🇲🇦", "HRG": "🇪🇬", "SOF": "🇧🇬",
    }
    AIRLINE_NAMES = {
        "FR": "Ryanair", "U2": "easyJet", "EW": "Eurowings", "W6": "Wizz Air",
        "LH": "Lufthansa", "DE": "Condor", "TK": "Turkish Airlines",
        "KL": "KLM", "AF": "Air France", "BA": "British Airways",
        "VY": "Vueling", "TP": "TAP Portugal", "SK": "SAS", "A3": "Aegean",
        "OS": "Austrian Airlines", "AZ": "ITA Airways", "X3": "TUI fly",
        "PC": "Pegasus", "DY": "Norwegian", "D8": "Norwegian", "DI": "Norwegian",
        "LO": "LOT", "XQ": "SunExpress", "GQ": "Sky Express",
        "QR": "Qatar Airways", "EK": "Emirates", "LX": "Swiss",
        "IB": "Iberia", "UX": "Air Europa", "SN": "Brussels Airlines",
        "OU": "Croatia Airlines", "OK": "Czech Airlines", "BT": "airBaltic",
        "PS": "Ukraine Intl.", "RO": "TAROM", "FB": "Bulgaria Air",
        "HV": "Transavia", "TO": "Transavia France", "LS": "Jet2",
        "W4": "Wizz Air Malta", "W9": "Wizz Air UK", "QS": "Smartwings",
        "XR": "Corendon Europe", "XC": "Corendon Dutch",
        "EI": "Aer Lingus", "AY": "Finnair", "BJ": "Nouvelair",
    }

    source = "mock"
    all_trips = []

    if amadeus.is_configured:
        fri = next_fri
        sun = fri + timedelta(days=2)
        results = amadeus.search_weekend_trips(
            origin=airport,
            departure_date=fri.strftime("%Y-%m-%d"),
            return_date=sun.strftime("%Y-%m-%d"),
        )
        if results:
            source = "live"
            for r in results[:15]:
                code = r["dest"]
                city = CITY_NAMES.get(code, code)
                flag = COUNTRY_FLAGS.get(code, "✈️")
                airline = AIRLINE_NAMES.get(r.get("carrier", ""), r.get("carrier", "Verschiedene"))
                all_trips.append({
                    "destination": city, "destination_code": code,
                    "flag": flag,
                    "friday": fri.strftime("%Y-%m-%d"),
                    "sunday": sun.strftime("%Y-%m-%d"),
                    "friday_display": fri.strftime("%d.%m."),
                    "sunday_display": sun.strftime("%d.%m."),
                    "total_price": r["price"],
                    "currency": "EUR",
                    "outbound_airline": airline,
                    "return_airline": airline,
                    "booking_url": f"https://www.google.com/travel/flights?q=flights+{airport}+to+{code}+{fri.strftime('%Y-%m-%d')}+to+{sun.strftime('%Y-%m-%d')}"
                })

    if not all_trips:
        all_trips = get_mock_weekends(airport, weeks)

    return jsonify({"trips": all_trips, "airport": airport, "weeks": weeks, "source": source})


@app.route("/api/airports")
def airports():
    q = request.args.get("q", "").lower().strip()
    if not q:
        return jsonify({"airports": AIRPORTS[:20]})
    matches = [a for a in AIRPORTS if q in a["code"].lower() or q in a["name"].lower()]
    return jsonify({"airports": matches[:10]})


@app.route("/api/health")
def health():
    return jsonify({"status": "ok",
                    "kiwi": bool(KIWI_API_KEY and KIWI_API_KEY != "your_key_here"),
                    "amadeus": amadeus.is_configured,
                    "amadeus_token": bool(amadeus.access_token)})


if __name__ == "__main__":
    print("🛫 CheapFly API v2 running on http://localhost:5555")
    app.run(host="0.0.0.0", port=5555, debug=True)
