import gradio as gr
import csv, os, requests, pickle, pandas as pd
import json
from datetime import date

# Load dataset and similarity
movies = pickle.load(open("movies.pkl", "rb"))
similarity = pickle.load(open("similarity.pkl", "rb"))
movie_list = sorted(movies['title'].tolist())
OMDB_API_KEY = "f781f40c"

# Load credentials from CSV
def load_credentials():
    if not os.path.exists("users.csv"):
        with open("users.csv", "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["username", "password"])
    with open("users.csv", newline='') as file:
        return list(csv.reader(file))[1:]

def authenticate(username, password):
    credentials = load_credentials()
    return [username, password] in credentials

def register_user(username, password):
    credentials = load_credentials()
    if [username, password] not in credentials:
        with open("users.csv", "a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([username, password])
        return True
    return False

# Watchlist and History
watchlist = []
history = []

# Limit list to 3 items
def limit_list(lst, limit=3):
    return lst[-limit:]

def add_to_watchlist(title, genre, year):
    movie = {"title": title, "genre": genre, "year": year}
    if movie not in watchlist:
        watchlist.append(movie)
        watchlist[:] = limit_list(watchlist)
    return format_watchlist()

def add_to_history(title, genre, year):
    movie = {"title": title, "genre": genre, "year": year}
    if movie not in history:
        history.insert(0, movie)
        history[:] = limit_list(history)
    return format_history()

def format_watchlist():
    if not watchlist:
        return "<p>No movies in your watchlist yet.</p>"
    return "".join([f"<p>📽 <b>{m['title']}</b> ({m['year']}) - <em>{m['genre']}</em></p>" for m in watchlist])

def format_history():
    if not history:
        return "<p>No recent views yet.</p>"
    return "".join([f"<p>🎞 <b>{m['title']}</b> ({m['year']}) - <em>{m['genre']}</em></p>" for m in history])

# Recommend movie
def recommend_movie(selected_movie):
    try:
        selected_movie = selected_movie.lower()
        index = None

        for i, title in enumerate(movies['title']):
            if title.lower() == selected_movie:
                index = i
                break

        if index is None:
            return gr.update(visible=True, value="❌ Movie not found in dataset."), "", gr.update(visible=False), "", "", ""

        distances = similarity[index]
        movie_list_sorted = sorted(list(enumerate(distances)), reverse=True, key=lambda x: x[1])[1:21]

        results = []
        title = genre = year = ""

        for i in movie_list_sorted:
            title = movies.iloc[i[0]].title
            url = f"http://www.omdbapi.com/?apikey={OMDB_API_KEY}&t={title}"
            response = requests.get(url)
            data = response.json()

            if data.get("Response", "") == "False":
                continue

            title = data.get("Title", title)
            year = data.get("Year", "N/A")
            genre = data.get("Genre", "N/A")
            rating = data.get("imdbRating", "N/A")
            plot = data.get("Plot", "No plot available.")
            trailer_link = f"https://www.youtube.com/results?search_query={title}+official+trailer"

            info = f"{title} ({year})\n⭐ IMDb: {rating}\n🎭 Genre: {genre}\n📜 {plot}\n🔗 {trailer_link}"
            results.append(info)

        if not results:
            return gr.update(visible=True, value="⚠ No posters found."), "", gr.update(visible=False), "", "", ""

        combined_result = "\n\n".join(results)
        return gr.update(visible=False), combined_result, gr.update(visible=True), title, genre, year

    except Exception as e:
        print(f"Error: {e}")
        return gr.update(visible=True, value="⚠ Error fetching movie."), "", gr.update(visible=False), "", "", ""

def save_feedback_fn(text):
    if not text.strip():
        return gr.update(visible=True), gr.update(value="❌ Feedback cannot be empty.", visible=True)
    with open("feedback.txt", "a", encoding="utf-8") as f:
        f.write(text.strip() + "\n")
    return gr.update(visible=False), gr.update(value="✅ Thank you for your feedback!", visible=True)

# Logout handling
def logout():
    return gr.update(visible=True), gr.update(visible=False), gr.update(visible=False), gr.update(visible=False), gr.update(value="", visible=False), gr.update(value="", visible=False), gr.update(value="", visible=False)

# Daily movie block
daily_movies = [
    {"title": "The Pursuit of Happyness", "genre": "Drama, Biography", "year": "2006"},
    {"title": "Interstellar", "genre": "Sci-Fi, Adventure", "year": "2014"},
    {"title": "Zindagi Na Milegi Dobara", "genre": "Drama, Adventure", "year": "2011"},
    {"title": "The Dark Knight", "genre": "Action, Crime", "year": "2008"},
    {"title": "3 Idiots", "genre": "Comedy, Drama", "year": "2009"},
    {"title": "Parasite", "genre": "Thriller, Drama", "year": "2019"},
    {"title": "Dangal", "genre": "Biography, Sports", "year": "2016"},
    {"title": "Forrest Gump", "genre": "Drama, Romance", "year": "1994"},
    {"title": "Inception", "genre": "Sci-Fi, Action", "year": "2010"},
]

def get_daily_movie():
    today_index = date.today().day % len(daily_movies)
    movie = daily_movies[today_index]
    return f"""
    <div class='daily-widget'>
        <h3>🎬 Movie of the Day</h3>
        <p><strong>{movie['title']}</strong> ({movie['year']})</p>
        <p><em>{movie['genre']}</em></p>
    </div>
    """

# CSS
custom_css = """
body {
    background-color: #0d0d0d;
    font-family: 'Segoe UI', sans-serif;
    color: #ffffff;
    animation: fadeIn 2s ease-in;
    background-image: url('https://images.unsplash.com/photo-1601933471622-cd4b2c6e60c7?ixlib=rb-4.0.3&auto=format&fit=crop&w=1950&q=80');
    background-size: cover;
    background-position: center;
    background-repeat: no-repeat;
}
@keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
}
@keyframes slideInUp {
    0% {
        transform: translateY(100%);
        opacity: 0;
    }
    100% {
        transform: translateY(0);
        opacity: 1;
    }
}
.front-intro {
    animation: slideInUp 0.8s ease-out;
    background: rgba(0, 0, 0, 0.6);
    padding: 50px;
    border-radius: 20px;
    text-align: center;
    max-width: 600px;
    margin: 150px auto;
}
.container-wrapper {
    background: #1a1a1a;
    border: 2px solid #ffa500;
    padding: 20px;
    border-radius: 15px;
    margin: 20px 0 20px 200px;
    box-shadow: 0 0 15px rgba(255, 165, 0, 0.5);
    max-width: 600px;
    text-align: center;
}
button.smooth-glow {
    padding: 10px 20px;
    background-color: #ffa500;
    color: black;
    border: none;
    border-radius: 10px;
    cursor: pointer;
    transition: all 0.3s ease-in-out;
    font-weight: bold;
    font-size: 16px;
    margin: 5px auto;
    display: inline-block;
    width: fit-content;
}
button.smooth-glow:hover {
    background-color: #ffcc66;
    box-shadow: 0 0 10px #ffa500;
}
.snackbar {
    text-align: center;
    background: #262626;
    color: #ffa500;
    padding: 10px;
    border-radius: 8px;
    margin-top: 10px;
    font-size: 16px;
}
.side-nav {
    position: fixed;
    top: 20px;
    left: 20px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    z-index: 9999;
}
.side-nav button {
    padding: 8px 16px;
    font-size: 14px;
    background-color: #ffa500;
    color: #000;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    transition: background-color 0.3s, box-shadow 0.3s;
    font-weight: bold;
}
.side-nav button:hover {
    background-color: #ffcc66;
    box-shadow: 0 0 10px #ffa500;
}
.gallery-item img {
    border-radius: 10px;
    border: 2px solid orange;
}
.container-wrapper {
    max-width: 600px;
    margin: auto;
}
.daily-widget {
    background: #1a1a1a;
    border: 2px solid #ffa500;
    padding: 20px;
    border-radius: 15px;
    margin: 20px auto;
    box-shadow: 0 0 15px rgba(255, 165, 0, 0.5);
    max-width: 600px;
    text-align: center;
}

.daily-widget h3 {
    margin-bottom: 8px;
    font-size: 20px;
    color: #ffa500;
    display: inline-block;
    text-shadow: 1px 1px 3px black;
}

.daily-widget p {
    margin: 4px 0;
    font-size: 16px;
    color: #ffffff;
}
.container-wrapper {
    margin: 20px auto;
    padding: 20px;
    background: #1c1c1c;
    border-radius: 15px;
    box-shadow: 0 0 15px #ffa500;
    max-width: 700px;
}

.smooth-glow {
    background-color: #4b4b4b;
    border: none;
    padding: 10px 20px;
    border-radius: 10px;
    color: white;
    font-weight: bold;
    cursor: pointer;
    transition: all 0.3s ease;
    box-shadow: 0 0 10px #ffa500;
    margin: 10px;
}

.smooth-glow:hover {
    background-color: #ffa500;
    color: black;
}
"""

# UI
# Add these hidden variables above Blocks

with gr.Blocks(css=custom_css) as demo:
    title_var = gr.Textbox(visible=False)
    genre_var = gr.Textbox(visible=False)
    year_var = gr.Textbox(visible=False)

    gr.HTML("""<div style='text-align:center;'><h1>🎬 Welcome to MovieMania</h1><p><i>Find what you'll love to watch</i></p></div>
    <div class='side-nav'>
    <button onclick="document.querySelector('[id$=_login]').scrollIntoView({ behavior: 'smooth' })">🔐 Login</button>
    <button onclick="document.querySelector('[id$=_signup]').scrollIntoView({ behavior: 'smooth' })">🆕 Signup</button>
    <button onclick="document.querySelector('[id$=_recommend]').scrollIntoView({ behavior: 'smooth' })">🎮 Recommend</button>
    <button onclick="document.querySelector('[id$=_feedback]').scrollIntoView({ behavior: 'smooth' })">📝 Feedback</button>
    <button onclick="document.querySelector('[id$=_logout]').scrollIntoView({ behavior: 'smooth' })">🚪 Logout</button>
    </div>""")

    with gr.Column(elem_id="_login", elem_classes="container-wrapper") as login_column:
        gr.Markdown("## 🔐 Login")
        username = gr.Textbox(label="Username")
        password = gr.Textbox(label="Password", type="password")
        login_btn = gr.Button("Login", elem_classes="smooth-glow")
        login_status = gr.Textbox(visible=False)

    with gr.Column(elem_id="_signup", elem_classes="container-wrapper") as signup_column:
        gr.Markdown("## 🆕 Signup")
        new_username = gr.Textbox(label="New Username")
        new_password = gr.Textbox(label="New Password", type="password")
        signup_btn = gr.Button("Signup", elem_classes="smooth-glow")
        signup_status = gr.Textbox(visible=False)

    with gr.Column(visible=False, elem_id="_recommend", elem_classes="container-wrapper") as recommender_column:
        gr.Markdown("## 🎮 Movie Recommender")
        movie_select = gr.Dropdown(choices=movie_list, label="Select a Movie")
        recommend_btn = gr.Button("Recommend", elem_classes="smooth-glow")
        error_box = gr.Textbox(visible=False)
        gallery = gr.Gallery(label="Recommended Movies", columns=2, object_fit="contain")
        title_var = gr.Textbox(visible=False)
        genre_var = gr.Textbox(visible=False)
        year_var = gr.Textbox(visible=False)

    with gr.Column(visible=False) as watch_column:
        add_watchlist_btn = gr.Button("➕ Add to Watchlist", elem_classes="smooth-glow")
        mark_viewed_btn = gr.Button("👁 Mark as Viewed", elem_classes="smooth-glow")

    with gr.Column(elem_classes="container-wrapper"):
        gr.HTML("<h3 style='color:#ffa500;'>📌 Your Watchlist</h3>")
        watchlist_display = gr.HTML(value=format_watchlist())
        gr.HTML("<h3 style='color:#ffa500;'>🕓 Recently Viewed</h3>")
        history_display = gr.HTML(value=format_history())

    with gr.Column(elem_classes="container-wrapper"):
        gr.HTML(get_daily_movie())

    with gr.Column(visible=False, elem_id="_feedback", elem_classes="container-wrapper") as feedback_column:
        gr.Markdown("## 📝 Feedback")
        feedback_input = gr.Textbox(placeholder="Enter your feedback")
        feedback_submit = gr.Button("Submit Feedback", visible=False, elem_classes="smooth-glow")
        feedback_msg = gr.Markdown(visible=False)

    with gr.Column(visible=False, elem_id="_logout", elem_classes="container-wrapper") as logout_column:
        gr.Markdown("## 🚪 Logout")
        logout_button = gr.Button("Logout", elem_classes="smooth-glow")


    # --- Functions ---
    def handle_login(u, p):
        if authenticate(u, p):
            return True, gr.update(visible=True), gr.update(visible=True), gr.update(value="Login successful!", visible=True), gr.update(visible=True), gr.update(visible=False), gr.update(visible=False)
        return False, gr.update(visible=False), gr.update(visible=False), gr.update(value="Invalid credentials", visible=True), gr.update(visible=False), gr.update(visible=True), gr.update(visible=True)

    def handle_signup(u, p):
        if not u.strip() or not p.strip():
            return gr.update(value="❌ Username and Password cannot be empty.", visible=True)
        if register_user(u, p):
            return gr.update(value="✅ Signup successful! Please login.", visible=True)
        return gr.update(value="⚠ User already exists!", visible=True)

    def toggle_feedback_button(text):
        return gr.update(visible=bool(text.strip()))

        # Button logic
    login_btn.click(fn=handle_login, inputs=[username, password],
                outputs=[login_status, recommender_column, feedback_column, login_status, logout_column, signup_column, signup_status])
    signup_btn.click(fn=register_user, inputs=[new_username, new_password], outputs=[signup_status])
    recommend_btn.click(
    recommend_movie,
    inputs=movie_select,
    outputs=[error_box, recommendations_output, recommendations_output, title_var, genre_var, year_var])
    add_watchlist_btn.click(fn=add_to_watchlist, inputs=[title_var, genre_var, year_var], outputs=watchlist_display)
    mark_viewed_btn.click(fn=add_to_history, inputs=[title_var, genre_var, year_var], outputs=history_display)
    feedback_input.change(fn=lambda x: gr.update(visible=bool(x.strip())), inputs=feedback_input, outputs=feedback_submit)
    feedback_submit.click(fn=save_feedback_fn, inputs=feedback_input, outputs=[feedback_submit, feedback_msg])
    logout_button.click(fn=logout, outputs=[login_column, recommender_column, feedback_column, logout_column, login_status, feedback_input, feedback_msg])
    
if _name_ == "_main_":
    demo.launch()