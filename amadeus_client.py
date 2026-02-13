"""Amadeus API Client for CheapFly."""

import os
import time
import requests

class AmadeusClient:
    """Handles Amadeus Self-Service API authentication and flight searches."""

    BASE_URL = "https://test.api.amadeus.com"  # Use test environment (free tier)
    TOKEN_URL = f"{BASE_URL}/v1/security/oauth2/token"

    def __init__(self):
        self.api_key = os.getenv("AMADEUS_API_KEY", "")
        self.api_secret = os.getenv("AMADEUS_API_SECRET", "")
        self.access_token = None
        self.token_expires_at = 0

    @property
    def is_configured(self):
        return bool(self.api_key and self.api_secret)

    def _get_token(self):
        """Get or refresh OAuth2 access token."""
        if self.access_token and time.time() < self.token_expires_at - 60:
            return self.access_token

        try:
            resp = requests.post(self.TOKEN_URL, data={
                "grant_type": "client_credentials",
                "client_id": self.api_key,
                "client_secret": self.api_secret
            }, timeout=10)
            resp.raise_for_status()
            data = resp.json()
            self.access_token = data["access_token"]
            self.token_expires_at = time.time() + data.get("expires_in", 1799)
            return self.access_token
        except Exception as e:
            print(f"[Amadeus] Token error: {e}")
            return None

    def _headers(self):
        token = self._get_token()
        if not token:
            return None
        return {"Authorization": f"Bearer {token}"}

    def search_flights(self, origin, destination=None, date=None, return_date=None,
                       adults=1, max_results=20, nonstop=False):
        """Search for flight offers."""
        headers = self._headers()
        if not headers:
            return None

        params = {
            "originLocationCode": origin,
            "departureDate": date,
            "adults": adults,
            "max": min(max_results, 250),
            "currencyCode": "EUR"
        }
        if destination:
            params["destinationLocationCode"] = destination
        if return_date:
            params["returnDate"] = return_date
        if nonstop:
            params["nonStop"] = "true"

        try:
            # If no destination, use inspiration search
            if not destination:
                return self._search_inspiration(origin, date, headers, max_results)

            resp = requests.get(
                f"{self.BASE_URL}/v2/shopping/flight-offers",
                headers=headers, params=params, timeout=15
            )
            if resp.status_code == 401:
                # Token expired, retry
                self.access_token = None
                headers = self._headers()
                if not headers:
                    return None
                resp = requests.get(
                    f"{self.BASE_URL}/v2/shopping/flight-offers",
                    headers=headers, params=params, timeout=15
                )
            resp.raise_for_status()
            return self._parse_flight_offers(resp.json(), origin)
        except Exception as e:
            print(f"[Amadeus] Flight search error: {e}")
            return None

    def search_weekend_trips(self, origin, departure_date, return_date, destinations=None):
        """Search cheapest weekend round-trips by querying multiple popular destinations."""
        import concurrent.futures

        if not destinations:
            # Top European weekend destinations from German airports
            destinations = [
                "BCN", "MAD", "PMI", "AGP", "LHR", "STN", "FCO", "MXP",
                "CDG", "AMS", "IST", "AYT", "ATH", "LIS", "VIE", "CPH",
                "BUD", "PRG", "WAW", "KRK", "DUB", "BRU", "HER", "NAP",
                "ARN", "RAK", "SPU", "DBV", "SOF", "EDI", "VLC", "OPO",
            ]

        headers = self._headers()
        if not headers:
            return None

        results = []

        def _search_one(dest):
            try:
                params = {
                    "originLocationCode": origin,
                    "destinationLocationCode": dest,
                    "departureDate": departure_date,
                    "returnDate": return_date,
                    "adults": 1,
                    "max": 1,
                    "currencyCode": "EUR",
                }
                resp = requests.get(
                    f"{self.BASE_URL}/v2/shopping/flight-offers",
                    headers=headers, params=params, timeout=10
                )
                if resp.status_code == 200:
                    data = resp.json().get("data", [])
                    if data:
                        price = float(data[0]["price"]["total"])
                        # Get airline from first segment
                        segs = data[0].get("itineraries", [{}])[0].get("segments", [])
                        carrier = segs[0]["carrierCode"] if segs else "??"
                        return {"dest": dest, "price": round(price), "carrier": carrier}
            except Exception as e:
                print(f"[Amadeus] Weekend {origin}->{dest}: {e}")
            return None

        # Parallel requests (max 8 at a time to respect rate limits)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
            futures = {executor.submit(_search_one, d): d for d in destinations}
            for future in concurrent.futures.as_completed(futures, timeout=20):
                r = future.result()
                if r:
                    results.append(r)

        results.sort(key=lambda x: x["price"])
        print(f"[Amadeus] Weekend: {len(results)} destinations found from {origin}")
        return results

    def _search_inspiration(self, origin, date, headers, max_results=20):
        """Search cheapest destinations from an origin (Flight Inspiration)."""
        params = {
            "origin": origin,
            "maxPrice": 500,
            "max": min(max_results, 250)
        }
        if date:
            params["departureDate"] = date

        try:
            resp = requests.get(
                f"{self.BASE_URL}/v1/shopping/flight-destinations",
                headers=headers, params=params, timeout=15
            )
            if resp.status_code == 401:
                self.access_token = None
                headers = self._headers()
                if not headers:
                    return None
                resp = requests.get(
                    f"{self.BASE_URL}/v1/shopping/flight-destinations",
                    headers=headers, params=params, timeout=15
                )
            resp.raise_for_status()
            return self._parse_inspiration(resp.json(), origin)
        except Exception as e:
            print(f"[Amadeus] Inspiration search error: {e}")
            return None

    def search_cheapest_dates(self, origin, destination, month=None):
        """Find cheapest dates for a route."""
        headers = self._headers()
        if not headers:
            return None

        params = {
            "origin": origin,
            "destination": destination,
        }
        if month:
            # Amadeus expects departure date, we'll use first of month
            params["departureDate"] = f"{month}-01"

        try:
            resp = requests.get(
                f"{self.BASE_URL}/v1/shopping/flight-dates",
                headers=headers, params=params, timeout=15
            )
            resp.raise_for_status()
            return self._parse_cheapest_dates(resp.json())
        except Exception as e:
            print(f"[Amadeus] Cheapest dates error: {e}")
            return None

    def _parse_flight_offers(self, data, origin):
        """Parse Amadeus flight offers response into our format."""
        flights = []
        COUNTRY_MAP = {
            "ES": ("Spanien", "🇪🇸"), "GB": ("UK", "🇬🇧"), "IT": ("Italien", "🇮🇹"),
            "FR": ("Frankreich", "🇫🇷"), "NL": ("Niederlande", "🇳🇱"), "TR": ("Türkei", "🇹🇷"),
            "GR": ("Griechenland", "🇬🇷"), "PT": ("Portugal", "🇵🇹"), "AT": ("Österreich", "🇦🇹"),
            "DK": ("Dänemark", "🇩🇰"), "IE": ("Irland", "🇮🇪"), "PL": ("Polen", "🇵🇱"),
            "HU": ("Ungarn", "🇭🇺"), "CZ": ("Tschechien", "🇨🇿"), "SE": ("Schweden", "🇸🇪"),
            "NO": ("Norwegen", "🇳🇴"), "FI": ("Finnland", "🇫🇮"), "HR": ("Kroatien", "🇭🇷"),
            "MA": ("Marokko", "🇲🇦"), "EG": ("Ägypten", "🇪🇬"), "DE": ("Deutschland", "🇩🇪"),
            "CH": ("Schweiz", "🇨🇭"), "BE": ("Belgien", "🇧🇪"), "BG": ("Bulgarien", "🇧🇬"),
            "RO": ("Rumänien", "🇷🇴"), "RS": ("Serbien", "🇷🇸"), "AL": ("Albanien", "🇦🇱"),
            "LV": ("Lettland", "🇱🇻"), "EE": ("Estland", "🇪🇪"), "LT": ("Litauen", "🇱🇹"),
        }
        CITY_NAMES = {
            "BCN": "Barcelona", "MAD": "Madrid", "PMI": "Palma de Mallorca", "AGP": "Málaga",
            "ALC": "Alicante", "TFS": "Teneriffa", "LPA": "Gran Canaria", "FUE": "Fuerteventura",
            "LHR": "London", "STN": "London Stansted", "LGW": "London Gatwick",
            "FCO": "Rom", "MXP": "Mailand", "NAP": "Neapel", "VCE": "Venedig",
            "CDG": "Paris", "ORY": "Paris Orly",
            "AMS": "Amsterdam", "IST": "Istanbul", "AYT": "Antalya",
            "ATH": "Athen", "LIS": "Lissabon", "OPO": "Porto",
            "VIE": "Wien", "CPH": "Kopenhagen", "ARN": "Stockholm",
            "OSL": "Oslo", "HEL": "Helsinki", "DUB": "Dublin",
            "WAW": "Warschau", "KRK": "Krakau", "BUD": "Budapest", "PRG": "Prag",
            "BRU": "Brüssel", "ZRH": "Zürich", "BSL": "Basel",
            "SPU": "Split", "DBV": "Dubrovnik", "RAK": "Marrakesch",
            "HRG": "Hurghada", "SSH": "Sharm el-Sheikh",
            "HER": "Heraklion", "RHO": "Rhodos",
            "BER": "Berlin", "FRA": "Frankfurt", "MUC": "München",
            "DUS": "Düsseldorf", "HAM": "Hamburg", "CGN": "Köln/Bonn",
            "STR": "Stuttgart", "NUE": "Nürnberg",
        }
        AIRLINE_NAMES = {
            "FR": "Ryanair", "U2": "easyJet", "EW": "Eurowings", "W6": "Wizz Air",
            "LH": "Lufthansa", "DE": "Condor", "TK": "Turkish Airlines",
            "KL": "KLM", "AF": "Air France", "BA": "British Airways",
            "VY": "Vueling", "TP": "TAP", "SK": "SAS", "A3": "Aegean",
            "OS": "Austrian", "AZ": "ITA Airways", "X3": "TUI fly",
            "XQ": "SunExpress", "PC": "Pegasus", "XC": "Corendon",
            "EI": "Aer Lingus", "LO": "LOT", "OK": "Czech Airlines",
            "OU": "Croatia Airlines", "DY": "Norwegian", "NK": "Spirit",
        }
        AIRLINE_COLORS = {
            "Ryanair": "#003087", "easyJet": "#FF6600", "Eurowings": "#A6003A",
            "Wizz Air": "#CE0E71", "Lufthansa": "#05164D", "Condor": "#FFCC00",
            "Turkish Airlines": "#CC0000", "KLM": "#00A1E4", "Air France": "#002157",
            "British Airways": "#075AAA", "Vueling": "#FFD100", "TAP": "#007A33",
            "SAS": "#000080", "Aegean": "#003876", "Austrian": "#E20A17",
        }

        for offer in data.get("data", []):
            try:
                price = float(offer["price"]["total"])
                itineraries = offer.get("itineraries", [])
                if not itineraries:
                    continue

                outbound = itineraries[0]
                segments = outbound.get("segments", [])
                if not segments:
                    continue

                first_seg = segments[0]
                last_seg = segments[-1]
                dest_code = last_seg["arrival"]["iataCode"]
                carrier_code = first_seg["carrierCode"]
                airline = AIRLINE_NAMES.get(carrier_code, carrier_code)
                airline_color = AIRLINE_COLORS.get(airline, "#555555")
                city = CITY_NAMES.get(dest_code, dest_code)

                # Parse duration
                duration_str = outbound.get("duration", "PT0H")
                dur_hours = 0
                dur_mins = 0
                if "H" in duration_str:
                    dur_hours = int(duration_str.split("PT")[1].split("H")[0])
                if "M" in duration_str:
                    m_part = duration_str.split("H")[-1] if "H" in duration_str else duration_str.split("PT")[1]
                    dur_mins = int(m_part.replace("M", ""))
                total_min = dur_hours * 60 + dur_mins

                dep_time = first_seg["departure"].get("at", "")[:16].split("T")[-1][:5]
                arr_time = last_seg["arrival"].get("at", "")[:16].split("T")[-1][:5]

                stops = len(segments) - 1

                # Determine country
                country_name = city
                country_flag = "✈️"
                # Try to find country from our airport DB
                for cc, (cname, cflag) in COUNTRY_MAP.items():
                    # Simple heuristic based on known airports
                    pass

                flight = {
                    "destination": city,
                    "destination_code": dest_code,
                    "country": country_name,
                    "flag": country_flag,
                    "price": round(price),
                    "currency": "EUR",
                    "airline": airline,
                    "airline_color": airline_color,
                    "departure": dep_time,
                    "arrival": arr_time,
                    "duration": f"{dur_hours}h {dur_mins:02d}m",
                    "duration_min": total_min,
                    "stops": stops,
                    "price_type": "roundtrip" if len(itineraries) > 1 else "oneway",
                    "booking_url": f"https://www.google.com/travel/flights?q=flights+{origin}+to+{dest_code}"
                }

                # Return flight info
                if len(itineraries) > 1:
                    ret = itineraries[1]
                    ret_segs = ret.get("segments", [])
                    if ret_segs:
                        ret_first = ret_segs[0]
                        ret_last = ret_segs[-1]
                        ret_carrier = AIRLINE_NAMES.get(ret_first["carrierCode"], ret_first["carrierCode"])
                        ret_dur = ret.get("duration", "PT0H")
                        ret_h = int(ret_dur.split("PT")[1].split("H")[0]) if "H" in ret_dur else 0
                        ret_m_part = ret_dur.split("H")[-1] if "H" in ret_dur else ret_dur.split("PT")[1]
                        ret_m = int(ret_m_part.replace("M", "")) if "M" in ret_m_part else 0
                        flight["return_flight"] = {
                            "departure": ret_first["departure"].get("at", "")[:16].split("T")[-1][:5],
                            "arrival": ret_last["arrival"].get("at", "")[:16].split("T")[-1][:5],
                            "duration": f"{ret_h}h {ret_m:02d}m",
                            "airline": ret_carrier,
                            "airline_color": AIRLINE_COLORS.get(ret_carrier, "#555"),
                            "stops": len(ret_segs) - 1
                        }

                flights.append(flight)
            except (KeyError, ValueError, IndexError) as e:
                print(f"[Amadeus] Parse error: {e}")
                continue

        flights.sort(key=lambda x: x["price"])
        return flights

    def _parse_inspiration(self, data, origin):
        """Parse flight inspiration/destination response."""
        flights = []
        for item in data.get("data", []):
            try:
                dest_code = item.get("destination", "")
                price = float(item.get("price", {}).get("total", 0))
                dep_date = item.get("departureDate", "")
                ret_date = item.get("returnDate", "")

                flights.append({
                    "destination": dest_code,
                    "destination_code": dest_code,
                    "country": "",
                    "flag": "✈️",
                    "price": round(price),
                    "currency": "EUR",
                    "airline": "Verschiedene",
                    "airline_color": "#555",
                    "departure": dep_date,
                    "arrival": "",
                    "duration": "",
                    "duration_min": 0,
                    "stops": 0,
                    "price_type": "roundtrip" if ret_date else "oneway",
                    "booking_url": f"https://www.google.com/travel/flights?q=flights+{origin}+to+{dest_code}"
                })
            except (KeyError, ValueError):
                continue

        flights.sort(key=lambda x: x["price"])
        return flights

    def _parse_cheapest_dates(self, data):
        """Parse cheapest dates response into calendar prices."""
        prices = {}
        for item in data.get("data", []):
            try:
                date = item.get("departureDate", "")
                price = round(float(item.get("price", {}).get("total", 0)))
                if date and price > 0:
                    prices[date] = price
            except (KeyError, ValueError):
                continue
        return prices
