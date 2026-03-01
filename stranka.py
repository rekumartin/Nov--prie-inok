import requests
from flask import Flask, request
import random
import hashlib
from html import escape

app = Flask(__name__)

BASE_SEARCH_URL = "https://www.thecocktaildb.com/api/json/v1/1/search.php?s="
FILTER_URL = "https://www.thecocktaildb.com/api/json/v1/1/filter.php?i="
LOOKUP_URL = "https://www.thecocktaildb.com/api/json/v1/1/lookup.php?i="

ALCOHOL_MENU = ["Vodka","Rum","Gin","Tequila","Whiskey","Brandy","Cognac","Vermouth","Triple Sec","Liqueur"]

INFO_BUBBLES = [
    "Classic Martini invented in late 1800s",
    "Try Grey Goose Vodka for smooth cocktails",
    "Bacardi Rum is perfect for Mojitos",
    "Fun fact: The Margarita is named after a woman",
    "Gin and tonic was originally medicinal",
    "Triple Sec adds sweet citrus flavor",
    "Use fresh herbs for amazing flavor",
    "Old Fashioned is a whiskey classic",
    "Tequila sunrise looks stunning with orange juice"
]

def get_info(name):
    index = int(hashlib.md5(name.encode()).hexdigest(), 16) % len(INFO_BUBBLES)
    return INFO_BUBBLES[index]

def fetch_details(ids):
    cocktails = []
    for cid in ids:
        resp = requests.get(LOOKUP_URL + cid)
        if resp.status_code == 200:
            drinks = resp.json().get("drinks")
            if drinks:
                cocktails.append(drinks[0])
    return cocktails

def get_cocktails(search="", alcohols=None):
    if alcohols is None:
        alcohols = []

    cocktails = []
    if alcohols:
        id_sets = []
        for alc in alcohols:
            resp = requests.get(FILTER_URL + alc)
            if resp.status_code == 200:
                drinks = resp.json().get("drinks")
                if drinks:
                    id_sets.append(set(d["idDrink"] for d in drinks))
        if id_sets:
            common_ids = set.intersection(*id_sets)
            cocktails = fetch_details(list(common_ids))
        return cocktails

    if search:
        resp = requests.get(BASE_SEARCH_URL + search)
        if resp.status_code == 200:
            drinks = resp.json().get("drinks")
            if drinks:
                cocktails.extend(drinks)
        return cocktails

    letters = list("abcdefghijklmnopqrstuvwxyz")
    random.shuffle(letters)
    seen_ids = set()
    for letter in letters:
        resp = requests.get(BASE_SEARCH_URL + letter)
        if resp.status_code == 200:
            drinks = resp.json().get("drinks")
            if drinks:
                for d in drinks:
                    if d["idDrink"] not in seen_ids:
                        cocktails.append(d)
                        seen_ids.add(d["idDrink"])
                    if len(cocktails) >= 30:
                        break
        if len(cocktails) >= 30:
            break
    return cocktails

@app.route("/")
def home():
    search_query = request.args.get("search", "").strip()
    selected_alcohols = request.args.getlist("alcohol")
    sort_by = request.args.get("sort", "random")
    alcoholic_type = request.args.get("type", "all")

    cocktails = get_cocktails(search_query, selected_alcohols)

    if alcoholic_type != "all":
        cocktails = [c for c in cocktails if c.get("strAlcoholic","").lower().startswith(alcoholic_type)]

    if sort_by == "az":
        cocktails.sort(key=lambda x: x.get("strDrink",""))
    elif sort_by == "za":
        cocktails.sort(key=lambda x: x.get("strDrink",""), reverse=True)
    else:
        random.shuffle(cocktails)

    display_cards = cocktails[:10] if cocktails else []

    cards = ""
    modals = ""

    for idx, drink in enumerate(display_cards):
        name = escape(drink.get("strDrink", "Unknown"))
        drink_id = drink.get("idDrink")
        image = escape(drink.get("strDrinkThumb", ""))
        instructions = escape(drink.get("strInstructions", "No instructions available"))

        ingredients_list = []
        for i in range(1, 16):
            ing = drink.get(f"strIngredient{i}")
            measure = drink.get(f"strMeasure{i}")
            if ing:
                ingredients_list.append(escape(f"{measure.strip()+' ' if measure else ''}{ing.strip()}"))
        ingredient_text = "<br>".join(ingredients_list)

        cards += f"""
        <div class="card">
            <div class="fav" onclick="toggleFav('{drink_id}')">♡</div>
            <img src="{image}" alt="{name}">
            <h3>{name}</h3>
            <div class="info-bubble">{get_info(name)}</div>
            <div class="rating" data-id="{drink_id}">★★★★★</div>
            <button onclick="openModal('modal{idx}')">View</button>
        </div>
        """

        modals += f"""
        <div id="modal{idx}" class="modal" style="display:none;">
            <div class="modal-content">
                <span class="close" onclick="closeModal('modal{idx}')">&times;</span>
                <h2>{name}</h2>
                <img src="{image}" style="width:220px;border-radius:12px;margin:10px 0;">
                <h3>Ingredients:</h3>
                <p>{ingredient_text}</p>
                <h3>Instructions:</h3>
                <p>{instructions}</p>
            </div>
        </div>
        """

    alcohol_buttons = ""
    for alc in ALCOHOL_MENU:
        alcohol_buttons += f"""
        <button type="button" class="filter-btn" onclick="toggleAlcohol('{alc}')">{alc}</button>
        """

    html_template = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title> Cocktail Lounge</title>
        <style>
            /* Intro animation */
            #intro {{
                position:fixed;top:0;left:0;width:100%;height:100%;
                background:#0f0c29;display:flex;justify-content:center;align-items:center;
                color:white;font-size:48px;font-weight:bold;z-index:9999;
                animation:introSlide 2s forwards;
            }}
            @keyframes introSlide {{
                0% {{opacity:1; transform:translateY(0%);}}
                80% {{opacity:1; transform:translateY(0%);}}
                100% {{opacity:0; transform:translateY(-100%); display:none;}}
            }}

            body {{
                margin:0;font-family:'Segoe UI', Arial, sans-serif;
                background:linear-gradient(135deg,#0f0c29,#302b63,#24243e);
                background-size:400% 400%;animation:bg 12s infinite alternate;color:white;overflow-x:hidden;transition:0.4s;
            }}
            body.light {{background:linear-gradient(135deg,#f5f7fa,#c3cfe2);color:#111;}}
            @keyframes bg {{0%{{background-position:0% 50%;}}100%{{background-position:100% 50%;}}}}
            h1 {{text-align:center;font-size:42px;background:linear-gradient(90deg,#ff00cc,#00ffff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}}
            .topbar {{text-align:center;margin:20px;}}
            input, select {{padding:10px;border-radius:8px;border:none;margin:4px;}}
            button {{padding:8px 14px;border:none;border-radius:8px;cursor:pointer;margin:4px;background:linear-gradient(90deg,#ff00cc,#00ffff);color:white;transition:0.3s;}}
            .filter-menu {{display:flex;justify-content:center;flex-wrap:wrap;gap:8px;margin-bottom:20px;opacity:0;transition:1s;}}
            .filter-menu.show {{opacity:1;}}
            .filter-btn.active {{ background:linear-gradient(90deg,#00ffff,#00ff88); }}
            .container {{display:flex;flex-wrap:wrap;gap:20px;justify-content:center;padding:20px;opacity:0;transition:1s;}}
            .container.show {{opacity:1;}}
            .card {{position:relative;background:rgba(255,255,255,0.08);backdrop-filter:blur(12px);border-radius:16px;padding:15px;width:200px;text-align:center;transition:0.4s;}}
            .card:hover {{transform:translateY(-6px);box-shadow:0 0 20px rgba(0,255,255,0.6);}}
            .card img {{width:100%;height:150px;object-fit:cover;border-radius:12px;}}
            .info-bubble {{font-size:12px;color:#00ffff;margin:6px 0;}}
            .fav {{position:absolute;top:10px;right:12px;cursor:pointer;font-size:20px;}}
            .rating {{cursor:pointer;font-size:18px;margin:8px 0;color:gold;}}

            /* Modal styling with neon glow */
            .modal {{display:none;position:fixed;top:0; left:0;width:100%; height:100%;background:rgba(0,0,0,0.8);justify-content:center;align-items:center;z-index:1000;}}
            .modal-content {{
                background:rgba(0,0,0,0.95);
                border-radius:18px;padding:25px;width:85%; max-width:650px;text-align:center;
                border:3px solid #0ff; /* neon cyan border */
                box-shadow:
                    0 0 15px #0ff,
                    0 0 30px #0ff,
                    0 0 45px #ff00cc,
                    0 0 60px #ff00cc;
                animation: neonGlow 2s infinite alternate;
            }}
            @keyframes neonGlow {{
                0% {{ box-shadow: 0 0 15px #0ff,0 0 30px #0ff,0 0 45px #ff00cc,0 0 60px #ff00cc; }}
                100% {{ box-shadow: 0 0 25px #0ff,0 0 50px #0ff,0 0 60px #ff00cc,0 0 90px #ff00cc; }}
            }}
            .close {{float:right;font-size:28px;cursor:pointer;color:#ff00cc;}}
            .close:hover {{color:#00ffff;}}
        </style>
    </head>
    <body>
        <div id="intro">🍹 Welcome to Cocktail Lounge</div>
        <h1>🍹 Ultimat Cocktail Lounge</h1>
        <div class="topbar">
            <form>
                <input name="search" placeholder="Search..." value="{escape(search_query)}">
                <select name="type">
                    <option value="all">All</option>
                    <option value="alcoholic">Alcoholic</option>
                    <option value="non alcoholic">Non-Alcoholic</option>
                </select>
                <select name="sort">
                    <option value="random">Random</option>
                    <option value="az">A-Z</option>
                    <option value="za">Z-A</option>
                </select>
                <button type="submit">Apply</button>
            </form>
        </div>
        <div class="filter-menu" id="filterMenu">{alcohol_buttons}</div>
        <div class="container" id="cardsContainer">{cards}</div>
        {modals}
        <script>
            function toggleAlcohol(alcohol){{
                const url=new URL(window.location);
                const params=url.searchParams;
                let current=params.getAll("alcohol");
                if(current.includes(alcohol)){{current=current.filter(a=>a!==alcohol);}}else{{current.push(alcohol);}}
                params.delete("alcohol");
                current.forEach(a=>params.append("alcohol",a));
                window.location.search=params.toString();
            }}
            function openModal(id){{document.getElementById(id).style.display="flex";}}
            function closeModal(id){{document.getElementById(id).style.display="none";}}
            function toggleFav(id){{
                let favs=JSON.parse(localStorage.getItem("favs")||"[]");
                if(favs.includes(id)){{favs=favs.filter(f=>f!==id);}}else{{favs.push(id);}}
                localStorage.setItem("favs",JSON.stringify(favs));location.reload();
            }}
            document.querySelectorAll(".rating").forEach(el=>{{
                let el_id=el.dataset.id;
                let saved=localStorage.getItem("rating_"+el_id);
                if(saved) el.innerHTML=saved;
                el.addEventListener("click", function(e){{ 
                    let rect=this.getBoundingClientRect();
                    let stars=Math.ceil((e.clientX-rect.left)/rect.width*5);
                    let value="★★★★★".slice(0,stars)+"☆☆☆☆☆".slice(0,5-stars);
                    this.innerHTML=value;
                    localStorage.setItem("rating_"+el_id,value);
                }});
            }});
            setTimeout(()=>{{
                document.getElementById("cardsContainer").classList.add("show");
                document.getElementById("filterMenu").classList.add("show");
            }},2000);
        </script>
    </body>
    </html>
    """
    return html_template

if __name__ == "__main__":
    app.run(debug=True)