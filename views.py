from django.shortcuts import render
import requests
from datetime import datetime
import pytz
import os

# File to store recent searches
RECENT_SEARCHES_FILE = "recent_searches.txt"

def save_search(city):
    """Save city name to a local file (keep max 10 recent searches)."""
    if not city:
        return
    searches = []
    if os.path.exists(RECENT_SEARCHES_FILE):
        with open(RECENT_SEARCHES_FILE, "r") as f:
            searches = [line.strip() for line in f.readlines()]
    if city not in searches:
        searches.insert(0, city)
    else:
        searches.remove(city)
        searches.insert(0, city)
    searches = searches[:10]  # Keep only 10 recent searches
    with open(RECENT_SEARCHES_FILE, "w") as f:
        for s in searches:
            f.write(s + "\n")

def load_recent_searches():
    """Load recent searches from the file."""
    if os.path.exists(RECENT_SEARCHES_FILE):
        with open(RECENT_SEARCHES_FILE, "r") as f:
            return [line.strip() for line in f.readlines()]
    return []

def home(request):
    weather_data = None
    suggestion = None
    nearby_places = []
    error_message = None
    background_class = "default-bg"
    recent_searches = load_recent_searches()

    if request.method == "POST":
        city = request.POST.get("city")
        lat = request.POST.get("lat")
        lon = request.POST.get("lon")
        category = request.POST.get("category", "cafe")

        WEATHER_API_KEY = "51b256a477744857ab4142527251810"
        GEOAPIFY_KEY = "29f7350d5b7045f9940973358fc11f39"

        try:
            if lat and lon:
                weather_url = f"https://api.weatherapi.com/v1/current.json?key={WEATHER_API_KEY}&q={lat},{lon}"
            else:
                weather_url = f"https://api.weatherapi.com/v1/current.json?key={WEATHER_API_KEY}&q={city}"

            weather_response = requests.get(weather_url)
            data = weather_response.json()

            # Handle invalid city
            if "error" in data:
                error_message = data["error"].get("message", "Invalid city name. Please check and try again.")
            
            elif "current" in data:
                temp = data["current"]["temp_c"]
                condition = data["current"]["condition"]["text"]
                lat = data["location"]["lat"]
                lon = data["location"]["lon"]

                # Save search
                if city:
                    save_search(city)
                    recent_searches = load_recent_searches()

                # Local time
                tz_name = data["location"]["tz_id"]
                local_tz = pytz.timezone(tz_name)
                local_time = datetime.now(local_tz)
                formatted_time = local_time.strftime("%I:%M %p")

                # Smart suggestion logic
                condition_lower = condition.lower()

                if "rain" in condition_lower:
                    suggestion = "Looks rainy ☔ — maybe visit a nearby café and don't forget an umbrella"
                    default_category = "catering.cafe"
                    background_class = "rainy-bg"
                elif any(word in condition_lower for word in ["cloud", "overcast", "fog", "mist"]):
                    suggestion = "A bit cloudy ☁️ — great for a quiet walk or a cozy meal."
                    default_category = "catering.restaurant"
                    background_class = "cloudy-bg"
                elif any(word in condition_lower for word in ["sun", "clear"]):
                    suggestion = "Sunny and bright ☀️ — perfect for a park day or outdoor café!"
                    default_category = "leisure.park"
                    background_class = "sunny-bg"
                elif temp > 30:
                    suggestion = "It’s hot! 🍦 Try some cool indoor spots like a mall or cinema."
                    default_category = "commercial.shopping_mall"
                    background_class = "hot-bg"
                elif temp < 15:
                    suggestion = "A bit chilly 🧣 — maybe see a movie or relax indoors."
                    default_category = "entertainment.cinema"
                    background_class = "cold-bg"
                else:
                    suggestion = "Nice weather! 🌳 Perfect for a walk in the park."
                    default_category = "leisure.park"
                    background_class = "pleasant-bg"

                # Category mapping
                category_map = {
                    "cafe": "catering.cafe",
                    "restaurant": "catering.restaurant",
                    "park": "leisure.park",
                    "museum": "entertainment.museum",
                    "mall": "commercial.shopping_mall",
                }
                place_type = category_map.get(category, default_category)

                weather_data = {
                    "city": data["location"]["name"],
                    "temperature": temp,
                    "condition": condition,
                    "icon": data["current"]["condition"]["icon"],
                    "latitude": lat,
                    "longitude": lon,
                    "time": formatted_time,
                }

                # Geoapify Nearby Places
                geo_url = (
                    f"https://api.geoapify.com/v2/places?"
                    f"categories={place_type}&filter=circle:{lon},{lat},5000"
                    f"&bias=proximity:{lon},{lat}&limit=8&apiKey={GEOAPIFY_KEY}"
                )

                geo_response = requests.get(geo_url)
                geo_data = geo_response.json()

                if "features" in geo_data:
                    for feature in geo_data["features"]:
                        props = feature["properties"]
                        place_id = props.get("place_id")

                        photo_url = (
                            f"https://maps.geoapify.com/v1/place-photo?"
                            f"apiKey={GEOAPIFY_KEY}&id={place_id}"
                        ) if place_id else None

                        nearby_places.append({
                            "name": props.get("name", "Unnamed place"),
                            "lat": feature["geometry"]["coordinates"][1],
                            "lon": feature["geometry"]["coordinates"][0],
                            "photo": photo_url,
                        })
                else:
                    error_message = "No nearby places found. Try a different category."
            
            else:
                error_message = "Unexpected response from weather service. Please try again later."

        except Exception as e:
            error_message = f"Error occurred: {str(e)}"

    return render(request, "core/home.html", {
        "weather_data": weather_data,
        "suggestion": suggestion,
        "nearby_places": nearby_places,
        "error_message": error_message,
        "background_class": background_class,
        "recent_searches": recent_searches,
    })
