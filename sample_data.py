"""Sample movie catalog, theatres, and showtimes for Movie Magic."""

THEATRES = [
    {
        "id": "imax-downtown",
        "name": "Movie Magic IMAX - Downtown",
        "location": "420 Velvet Ave, City Center",
        "amenities": ["IMAX Laser", "Dolby Atmos", "VIP Recliners"],
    },
    {
        "id": "cineplex-west",
        "name": "CinePlex Grand - Westside",
        "location": "880 Horizon Blvd, West Mall",
        "amenities": ["4K Projection", "7.1 Surround", "Gourmet Lounge"],
    },
    {
        "id": "starlight-central",
        "name": "Starlight Multiplex - Central",
        "location": "155 Aurora Plaza, Midtown",
        "amenities": ["Dolby Vision", "Plush Seating", "Express Snack Bar"],
    },
]

SHOW_TIMES = [
    "10:30 AM",
    "01:45 PM",
    "05:15 PM",
    "08:30 PM",
    "11:00 PM",
]

SAMPLE_MOVIES = [
    {
        "movie_id": "mov-001",
        "title": "Nebula Horizon",
        "genre": "Sci-Fi",
        "category": "popular",
        "rating": 8.9,
        "duration": "2h 28m",
        "language": "English",
        "release_year": 2026,
        "certificate": "PG-13",
        "price": 14.00,
        "director": "Elena Vance",
        "cast": ["Marcus Cole", "Aria Chen", "Julian Thorne"],
        "poster": "/static/images/posters/nebula-horizon.svg",
        "tagline": "Beyond the last star, silence speaks.",
        "description": (
            "When an interstellar relay mysteriously awakens near the edge of the Orion Arm, "
            "a deep-space salvage crew races against cosmic storms and corporate sabotage to "
            "unlock humanity's next chapter."
        ),
        "featured": True,
    },
    {
        "movie_id": "mov-002",
        "title": "Shadow Protocol",
        "genre": "Action",
        "category": "popular",
        "rating": 8.6,
        "duration": "2h 14m",
        "language": "English",
        "release_year": 2026,
        "certificate": "R",
        "price": 13.00,
        "director": "Darius Mercer",
        "cast": ["Liam Grayson", "Nadia Kurosawa", "Viktor Hale"],
        "poster": "/static/images/posters/shadow-protocol.svg",
        "tagline": "Every secret has a trigger.",
        "description": (
            "A former intelligence cryptographer is framed for a blackout across three capital "
            "cities and has 24 hours to expose a rogue syndicate operating inside the grid."
        ),
        "featured": False,
    },
    {
        "movie_id": "mov-003",
        "title": "Crimson Echoes",
        "genre": "Thriller",
        "category": "popular",
        "rating": 8.4,
        "duration": "2h 06m",
        "language": "English",
        "release_year": 2026,
        "certificate": "PG-13",
        "price": 12.00,
        "director": "Clara Moreau",
        "cast": ["Sienna Brooks", "Ethan Cross", "Helena Reyes"],
        "poster": "/static/images/posters/crimson-echoes.svg",
        "tagline": "The rain remembers every footprint.",
        "description": (
            "In a neon-lit coastal metropolis, an acoustic forensic analyst discovers a hidden "
            "frequency inside an unsolved cold case that puts her directly in the killer's path."
        ),
        "featured": False,
    },
    {
        "movie_id": "mov-004",
        "title": "Crown of Ember",
        "genre": "Fantasy",
        "category": "popular",
        "rating": 8.7,
        "duration": "2h 35m",
        "language": "English",
        "release_year": 2026,
        "certificate": "PG-13",
        "price": 14.00,
        "director": "Rowan Sterling",
        "cast": ["Freya Lindqvist", "Caspian Ward", "Idris Sol"],
        "poster": "/static/images/posters/crown-of-ember.svg",
        "tagline": "Rise from the ash of forgotten kingdoms.",
        "description": (
            "As an ancient eclipse approaches, a reluctant cartographer and an exiled phoenix "
            "guardian must unite fractured realms before eternal winter consumes the skies."
        ),
        "featured": False,
    },
    {
        "movie_id": "mov-005",
        "title": "Midnight Symphony",
        "genre": "Drama",
        "category": "latest",
        "rating": 8.5,
        "duration": "1h 58m",
        "language": "English",
        "release_year": 2026,
        "certificate": "PG",
        "price": 11.50,
        "director": "Mateo Alvarez",
        "cast": ["Noah Sterling", "Maya Lin", "Arthur Pendelton"],
        "poster": "/static/images/posters/midnight-symphony.svg",
        "tagline": "One final encore to mend the past.",
        "description": (
            "A celebrated cellist returning to her hometown conservatory confronts old rivalries "
            "and inspires a new generation of street musicians ahead of a historic gala."
        ),
        "featured": False,
    },
    {
        "movie_id": "mov-006",
        "title": "Velocity Zero",
        "genre": "Action",
        "category": "latest",
        "rating": 8.3,
        "duration": "2h 09m",
        "language": "English",
        "release_year": 2026,
        "certificate": "PG-13",
        "price": 13.50,
        "director": "Kenji Takahashi",
        "cast": ["Zane Mercer", "Camille Laurent", "Devon Brooks"],
        "poster": "/static/images/posters/velocity-zero.svg",
        "tagline": "No brakes. No borders. Pure adrenaline.",
        "description": (
            "When a prototype hyperloop train is hijacked mid-tunnel beneath the Alps, an "
            "engineers-turned-driver must decouple the reactor car before terminal velocity."
        ),
        "featured": False,
    },
    {
        "movie_id": "mov-007",
        "title": "Lumina & The Starlight Fox",
        "genre": "Animation",
        "category": "latest",
        "rating": 8.8,
        "duration": "1h 44m",
        "language": "English",
        "release_year": 2026,
        "certificate": "G",
        "price": 10.50,
        "director": "Hana Sato",
        "cast": ["Chloe Park", "Oliver Reed", "Tessa Vance"],
        "poster": "/static/images/posters/lumina-fox.svg",
        "tagline": "Every constellation holds a wish.",
        "description": (
            "A curious young lantern-maker follows a celestial fox into a floating cloud archipelago "
            "to restore the missing northern lights before the winter festival."
        ),
        "featured": False,
    },
    {
        "movie_id": "mov-008",
        "title": "Quantum Drift",
        "genre": "Sci-Fi",
        "category": "latest",
        "rating": 8.2,
        "duration": "2h 18m",
        "language": "English",
        "release_year": 2026,
        "certificate": "PG-13",
        "price": 13.00,
        "director": "Sofia Lind",
        "cast": ["Aiden Kael", "Rhea Kapoor", "Lucas Brandt"],
        "poster": "/static/images/posters/quantum-drift.svg",
        "tagline": "Two timelines. One choice.",
        "description": (
            "A physicist testing a micro-wormhole stabilizer accidentally swaps memories with "
            "her parallel self, triggering a race to realign both realities before collapse."
        ),
        "featured": False,
    },
]
