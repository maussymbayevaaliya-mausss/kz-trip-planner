"""Built-in data for the offline (no AI) plan.

Only well-known landmarks, with short neutral notes. No prices, no opening
hours and no booking claims, because those change and cannot be verified here.
Always check hours and prices before you go.
"""

INTERESTS = ("nature", "history", "food", "culture", "active", "family")


def _p(name, note, pref, tags):
    return {"name": name, "note": note, "pref": pref, "tags": tags}


DINNER = _p("Kazakh cuisine dinner", "Try beshbarmak, manty and baursak at a local restaurant.",
            "Evening", ("food", "culture"))

CITIES = {
    "Almaty": [
        _p("Green Bazaar", "Busy central market with fruit, nuts, spices and local dishes.",
           "Morning", ("food", "culture")),
        _p("Panfilov Park and Ascension Cathedral", "Green park with the colourful wooden Ascension Cathedral.",
           "Morning", ("history", "culture", "family")),
        _p("Central State Museum of Kazakhstan", "Museum about the history and culture of Kazakhstan.",
           "Afternoon", ("history", "culture")),
        _p("Zhibek Zholy pedestrian street (Arbat)", "Pedestrian street with cafes and shops.",
           "Afternoon", ("culture", "food", "family")),
        _p("Kok Tobe Hill", "Hilltop viewpoint over the city, reached by cable car or road.",
           "Evening", ("nature", "family", "culture")),
        _p("Medeu", "Mountain sports complex in the foothills of the Zailiysky Alatau.",
           "Morning", ("active", "nature")),
        _p("Shymbulak", "Mountain resort above Medeu, popular for skiing and mountain views.",
           "Afternoon", ("active", "nature")),
        _p("Big Almaty Lake", "Turquoise mountain lake south of the city.",
           "Morning", ("nature", "active")),
        DINNER,
    ],
    "Astana": [
        _p("Hazrat Sultan Mosque", "One of the largest mosques in Central Asia.",
           "Morning", ("culture", "history")),
        _p("National Museum of Kazakhstan", "Large museum about the history and culture of Kazakhstan.",
           "Morning", ("history", "culture")),
        _p("Baiterek Tower", "Landmark tower and symbol of the capital with a city viewpoint.",
           "Afternoon", ("culture", "family")),
        _p("Khan Shatyr", "Giant tent-shaped centre with shops and entertainment.",
           "Afternoon", ("family", "culture")),
        _p("Nur-Alem sphere", "Spherical EXPO 2017 building with exhibitions about energy.",
           "Afternoon", ("culture", "family")),
        _p("Presidential Park", "Large green park for a relaxed walk.",
           "Morning", ("nature", "family", "active")),
        _p("Ishim River embankment", "Riverside promenade for an easy walk.",
           "Evening", ("nature", "active", "family")),
        _p("Astana Opera", "Opera and ballet theatre in the city centre.",
           "Evening", ("culture",)),
        DINNER,
    ],
    "Shymkent": [
        _p("Local bazaar", "Fresh bread, fruit and local dishes at a city bazaar.",
           "Morning", ("food", "culture")),
        _p("Aksu-Zhabagly Nature Reserve", "Nature reserve in the western Tien Shan, usually visited as a day trip.",
           "Morning", ("nature", "active")),
        _p("Sayram", "Ancient town near Shymkent with historic mausoleums, usually a short trip.",
           "Morning", ("history", "culture")),
        _p("Dendropark", "Large park with a collection of trees and plants.",
           "Afternoon", ("nature", "family")),
        _p("Shymkent Zoo", "City zoo, suitable for a family visit.",
           "Afternoon", ("family", "nature")),
        _p("Ordabasy Square", "Central city square, good for an evening walk.",
           "Evening", ("history", "culture")),
        DINNER,
    ],
    "Turkistan": [
        _p("Mausoleum of Khoja Ahmed Yasawi", "UNESCO World Heritage mausoleum and the main sight of the city.",
           "Morning", ("history", "culture")),
        _p("Arystan Bab Mausoleum", "Historic mausoleum in the Turkistan region, usually a short trip from the city.",
           "Morning", ("history", "culture")),
        _p("Hilvet underground mosque", "Historic underground prayer room near the Yasawi complex.",
           "Afternoon", ("history", "culture")),
        _p("Rabiga Sultan Begim Mausoleum", "Historic mausoleum near the Yasawi complex.",
           "Afternoon", ("history",)),
        _p("Evening stroll in the city centre", "Easy walk around the central area after the day's visits.",
           "Evening", ("nature", "family", "culture")),
        DINNER,
    ],
}
