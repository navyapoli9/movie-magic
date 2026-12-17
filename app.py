"""Movie Magic - Flask Application for Online Movie Ticket Booking."""

import os
import re
import uuid
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Dict, List, Tuple
from urllib.parse import urlparse

from flask import (
    Flask,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from aws_service import AWSService
from config import Config
from sample_data import SHOW_TIMES, THEATRES

SEAT_ROWS = ["A", "B", "C", "D", "E", "F", "G", "H"]
VIP_ROWS = {"G", "H"}
SEATS_PER_ROW = 10
VALID_SEATS = {
    "{}{}".format(row, col)
    for row in SEAT_ROWS
    for col in range(1, SEATS_PER_ROW + 1)
}


def create_app(test_config: Dict[str, Any] = None) -> Flask:
    app = Flask(__name__)
    cfg = Config()
    if test_config:
        for key, value in test_config.items():
            setattr(cfg, key, value)

    app.config.from_object(cfg)
    aws = AWSService(cfg)

    # Seed sample movies automatically in local mode (and safely check in AWS mode)
    if cfg.STORAGE_MODE == "local":
        aws.seed_movies_if_empty()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def login_required(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            if not session.get("user_email"):
                flash("Please sign in to continue with your booking.", "info")
                return redirect(url_for("login", next=request.path))
            return view_func(*args, **kwargs)

        return wrapped

    def is_safe_redirect(target: str) -> bool:
        if not target:
            return False
        parsed = urlparse(target)
        return not parsed.netloc and not parsed.scheme and target.startswith("/")

    def get_upcoming_dates(days: int = 5) -> List[Dict[str, str]]:
        today = datetime.now()
        dates = []
        for idx in range(days):
            d = today + timedelta(days=idx)
            label = "Today" if idx == 0 else ("Tomorrow" if idx == 1 else d.strftime("%a"))
            dates.append({
                "value": d.strftime("%Y-%m-%d"),
                "day_label": label,
                "display": d.strftime("%b %d"),
                "full": d.strftime("%a, %b %d, %Y"),
            })
        return dates

    def calculate_booking_totals(
        base_price: float, seats: List[str]
    ) -> Tuple[float, float, float]:
        ticket_subtotal = 0.0
        for seat in seats:
            row_letter = seat[0]
            surcharge = cfg.VIP_SURCHARGE if row_letter in VIP_ROWS else 0.0
            ticket_subtotal += float(base_price) + surcharge
        convenience_fee = round(len(seats) * cfg.CONVENIENCE_FEE_PER_TICKET, 2)
        total_price = round(ticket_subtotal + convenience_fee, 2)
        return round(ticket_subtotal, 2), convenience_fee, total_price

    def filter_movies(
        movies: List[Dict[str, Any]],
        query: str = "",
        genre: str = "",
        category: str = "",
    ) -> List[Dict[str, Any]]:
        q_clean = query.strip().lower()
        genre_clean = genre.strip().lower()
        cat_clean = category.strip().lower()

        filtered = []
        for m in movies:
            if q_clean and q_clean not in m.get("title", "").lower():
                continue
            if genre_clean and genre_clean != "all" and m.get("genre", "").lower() != genre_clean:
                continue
            if cat_clean and cat_clean != "all" and m.get("category", "").lower() != cat_clean:
                continue
            filtered.append(m)
        return filtered

    @app.context_processor
    def inject_globals():
        return {
            "current_user": {
                "email": session.get("user_email"),
                "name": session.get("user_name"),
            }
            if session.get("user_email")
            else None,
            "storage_mode": cfg.STORAGE_MODE,
        }

    # ------------------------------------------------------------------
    # Public & Discovery Routes
    # ------------------------------------------------------------------
    @app.route("/")
    def home():
        movies = aws.list_movies()
        genres = sorted({m.get("genre", "") for m in movies if m.get("genre")})

        query = request.args.get("q", "").strip()
        selected_genre = request.args.get("genre", "").strip()

        if query or (selected_genre and selected_genre.lower() != "all"):
            search_results = filter_movies(movies, query=query, genre=selected_genre)
        else:
            search_results = None

        popular_movies = [m for m in movies if m.get("category") == "popular"]
        latest_movies = [m for m in movies if m.get("category") == "latest"]
        featured_movie = next((m for m in movies if m.get("featured")), movies[0] if movies else None)

        return render_template(
            "home.html",
            featured_movie=featured_movie,
            popular_movies=popular_movies,
            latest_movies=latest_movies,
            search_results=search_results,
            genres=genres,
            query=query,
            selected_genre=selected_genre,
        )

    @app.route("/movies")
    def movies_page():
        movies = aws.list_movies()
        genres = sorted({m.get("genre", "") for m in movies if m.get("genre")})
        query = request.args.get("q", "").strip()
        selected_genre = request.args.get("genre", "").strip()
        selected_category = request.args.get("category", "").strip()

        filtered = filter_movies(
            movies, query=query, genre=selected_genre, category=selected_category
        )
        return render_template(
            "movies.html",
            movies=filtered,
            genres=genres,
            query=query,
            selected_genre=selected_genre,
            selected_category=selected_category,
        )

    @app.route("/api/movies/search")
    def api_search_movies():
        movies = aws.list_movies()
        query = request.args.get("q", "").strip()
        genre = request.args.get("genre", "").strip()
        category = request.args.get("category", "").strip()
        results = filter_movies(movies, query=query, genre=genre, category=category)
        return jsonify({"movies": results, "count": len(results)})

    # ------------------------------------------------------------------
    # Authentication Routes
    # ------------------------------------------------------------------
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if session.get("user_email"):
            return redirect(url_for("home"))

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")
            subscribe_sns = request.form.get("subscribe_sns") == "on"

            if not name or len(name) < 2:
                flash("Please enter your full name (at least 2 characters).", "error")
                return render_template("register.html", name=name, email=email)

            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                flash("Please enter a valid email address.", "error")
                return render_template("register.html", name=name, email=email)

            if len(password) < 6:
                flash("Password must be at least 6 characters long.", "error")
                return render_template("register.html", name=name, email=email)

            if password != confirm_password:
                flash("Passwords do not match.", "error")
                return render_template("register.html", name=name, email=email)

            password_hash = generate_password_hash(password)
            created = aws.create_user(name=name, email=email, password_hash=password_hash)
            if not created:
                flash("An account with this email already exists. Please sign in.", "error")
                return render_template("register.html", name=name, email=email)

            if subscribe_sns:
                sns_sub = aws.subscribe_user_to_sns(email)
                if sns_sub.get("subscribed") and sns_sub.get("mode") == "aws":
                    flash(
                        "Account created! Check your inbox to confirm your Amazon SNS email subscription.",
                        "success",
                    )
                else:
                    flash("Welcome to Movie Magic! Your account has been created.", "success")
            else:
                flash("Welcome to Movie Magic! Your account has been created.", "success")

            session["user_email"] = email
            session["user_name"] = name
            return redirect(url_for("home"))

        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if session.get("user_email"):
            return redirect(url_for("home"))

        next_url = request.args.get("next") or request.form.get("next") or ""

        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            user = aws.get_user(email)
            if not user or not check_password_hash(user.get("password_hash", ""), password):
                flash("Invalid email or password. Please try again.", "error")
                return render_template("login.html", email=email, next_url=next_url)

            session["user_email"] = user["email"]
            session["user_name"] = user["name"]
            flash("Welcome back, {}!".format(user["name"]), "success")

            if is_safe_redirect(next_url):
                return redirect(next_url)
            return redirect(url_for("home"))

        return render_template("login.html", next_url=next_url)

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("home"))

    # ------------------------------------------------------------------
    # Booking & Seat Selection Routes
    # ------------------------------------------------------------------
    @app.route("/book/<movie_id>", methods=["GET", "POST"])
    def book_movie(movie_id: str):
        movie = aws.get_movie(movie_id)
        if not movie:
            flash("Movie not found.", "error")
            return redirect(url_for("movies_page"))

        dates = get_upcoming_dates(5)
        selected_theatre = request.values.get("theatre") or THEATRES[0]["name"]
        selected_date = request.values.get("show_date") or dates[0]["value"]
        selected_time = request.values.get("show_time") or SHOW_TIMES[2]

        if request.method == "POST":
            if not session.get("user_email"):
                flash("Please sign in to confirm your ticket booking.", "info")
                return redirect(url_for("login", next=url_for("book_movie", movie_id=movie_id)))

            raw_seats = request.form.get("selected_seats", "")
            seats = sorted({s.strip().upper() for s in raw_seats.split(",") if s.strip()})

            valid_theatre_names = {t["name"] for t in THEATRES}
            if selected_theatre not in valid_theatre_names:
                flash("Please select a valid theatre.", "error")
                return redirect(url_for("book_movie", movie_id=movie_id))

            if selected_time not in SHOW_TIMES:
                flash("Please select a valid show time.", "error")
                return redirect(url_for("book_movie", movie_id=movie_id))

            if not seats:
                flash("Please select at least one seat before confirming.", "error")
                return redirect(
                    url_for(
                        "book_movie",
                        movie_id=movie_id,
                        theatre=selected_theatre,
                        show_date=selected_date,
                        show_time=selected_time,
                    )
                )

            invalid_seats = [s for s in seats if s not in VALID_SEATS]
            if invalid_seats:
                flash("Invalid seat selection detected.", "error")
                return redirect(url_for("book_movie", movie_id=movie_id))

            subtotal, convenience_fee, total_price = calculate_booking_totals(
                float(movie["price"]), seats
            )

            booking_id = "MM-{}-{}".format(
                datetime.now().strftime("%Y%m%d"),
                uuid.uuid4().hex[:6].upper(),
            )

            booking_payload = {
                "booking_id": booking_id,
                "user_email": session["user_email"],
                "user_name": session["user_name"],
                "movie_id": movie["movie_id"],
                "movie_title": movie["title"],
                "movie_poster": movie["poster"],
                "movie_genre": movie["genre"],
                "theatre": selected_theatre,
                "show_date": selected_date,
                "show_time": selected_time,
                "seats": seats,
                "ticket_subtotal": subtotal,
                "convenience_fee": convenience_fee,
                "total_price": total_price,
            }

            try:
                saved_booking = aws.create_booking(booking_payload)
            except ValueError as conflict_err:
                flash(str(conflict_err), "error")
                return redirect(
                    url_for(
                        "book_movie",
                        movie_id=movie_id,
                        theatre=selected_theatre,
                        show_date=selected_date,
                        show_time=selected_time,
                    )
                )

            sns_result = aws.send_booking_confirmation_email(saved_booking)
            session["last_sns_status"] = sns_result

            return redirect(url_for("booking_confirmation", booking_id=booking_id))

        booked_seats = aws.get_booked_seats(
            movie_id, selected_theatre, selected_date, selected_time
        )

        return render_template(
            "book.html",
            movie=movie,
            theatres=THEATRES,
            dates=dates,
            show_times=SHOW_TIMES,
            selected_theatre=selected_theatre,
            selected_date=selected_date,
            selected_time=selected_time,
            booked_seats=booked_seats,
            seat_rows=SEAT_ROWS,
            vip_rows=list(VIP_ROWS),
            seats_per_row=SEATS_PER_ROW,
            vip_surcharge=cfg.VIP_SURCHARGE,
            convenience_fee=cfg.CONVENIENCE_FEE_PER_TICKET,
        )

    @app.route("/api/seats")
    def api_seats():
        movie_id = request.args.get("movie_id", "")
        theatre = request.args.get("theatre", "")
        show_date = request.args.get("show_date", "")
        show_time = request.args.get("show_time", "")

        if not all([movie_id, theatre, show_date, show_time]):
            return jsonify({"error": "Missing show parameters"}), 400

        booked_seats = aws.get_booked_seats(movie_id, theatre, show_date, show_time)
        return jsonify({"booked_seats": booked_seats})

    @app.route("/booking/confirmation/<booking_id>")
    @login_required
    def booking_confirmation(booking_id: str):
        booking = aws.get_booking(booking_id)
        if not booking or booking.get("user_email") != session.get("user_email"):
            flash("Booking not found.", "error")
            return redirect(url_for("my_bookings"))

        sns_status = session.pop("last_sns_status", None)
        return render_template(
            "confirmation.html",
            booking=booking,
            sns_status=sns_status,
        )

    @app.route("/my-bookings")
    @login_required
    def my_bookings():
        bookings = aws.get_user_bookings(session["user_email"])
        return render_template("my_bookings.html", bookings=bookings)

    @app.route("/health")
    def health():
        return jsonify({
            "status": "ok",
            "app": "Movie Magic",
            "storage_mode": cfg.STORAGE_MODE,
        })

    return app


app = create_app()

if __name__ == "__main__":
    cfg = Config()
    app.run(host=cfg.HOST, port=cfg.PORT, debug=cfg.DEBUG)
