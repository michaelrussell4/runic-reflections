# pylint: disable=missing-function-docstring,missing-module-docstring

import json
import os
import sys
from datetime import datetime
from math import ceil
from string import capwords

from pelican import signals

_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

AUTHOR = "Michael Russell"
SITENAME = "Runic Reflections"
SITE_DESCRIPTION = "A digital collection of poems, essays, reviews, and short stories exploring philosophy, nature, and the human condition."
SITE_KEYWORDS = "poetry, essays, short stories, reviews, reflections, philosophy, literature"
SITEURL = ""
AUTHOR_SLUG = "michael-russell"
AUTHOR_EMAIL = None  # Not publicly displayed

PATH = "content"
ARTICLE_PATHS = ["poetry"]
ARTICLE_SAVE_AS = "{date:%Y}/{slug}.html"
ARTICLE_URL = "{date:%Y}/{slug}.html"
ARTICLE_ORDER_BY = "reversed-date"

TIMEZONE = "America/Denver"

DEFAULT_LANG = "en"

STANDARD_TAG_DEFINITIONS = {
    "allegory": "parables, fables, extended metaphors, and symbolic tales",
    "childrens": "nursery rhymes, bedtime verse, and playful kid-friendly pieces",
    "cryptic": "riddles, ciphers, puzzles, veiled allusions, and hidden meanings",
    "culture": "modernity, society, media, politics, institutions, and contemporary life",
    "devotional": "prayers, psalms, praise, worship, and personal cries to God",
    "epistemology": "truth, knowledge, doubt, logic, perception, and skepticism",
    "existential": "meaning of life, purpose, mortality, ennui, and the human condition",
    "family": "marriage, parenting, home, childhood, and domestic life",
    "fantasy": "magic, ghosts, monsters, whimsical creatures, and imaginative worlds",
    "humor": "lighthearted comedy, silliness, absurdity, and playful wit",
    "language": "linguistics, etymology, archaic dialects, grammar, and how words shape meaning",
    "melancholy": "grief, gloom, sorrow, burnout, longing, and inner struggle",
    "morality": "virtue, vice, ego, pride, humility, self-will, and conscience",
    "mythology": "Norse, Greek, Egyptian, or classical myths, legends, and archetypes",
    "nature": "animals, plants, seasons, landscapes, and nature's beauty or harshness",
    "psychology": "mind, consciousness, self-deception, emotion, dreams, and human behavior",
    "satire": "irony, parody, lampooning, and pointed critique of folly or hypocrisy",
    "science": "math, physics, computing, AI, and scientific inquiry or skepticism",
    "theology": "God, scripture, doctrine, theodicy, creation, and religious philosophy",
    "wordplay": "puns, homophones, lipograms, alliteration, rhyme games, and idioms",
}

STANDARD_TAGS = tuple(STANDARD_TAG_DEFINITIONS.keys())

# Feed generation
SOCIAL = None  # Can add social media links here if desired
FEED_DOMAIN = "https://runicreflections.com"
FEED_ALL_ATOM = None
FEED_ALL_RSS = None
CATEGORY_FEED_ATOM = None
TRANSLATION_FEED_ATOM = None
AUTHOR_FEED_ATOM = None
AUTHOR_FEED_RSS = None

DEFAULT_PAGINATION = 6
USE_FOLDER_AS_CATEGORY = True
DEFAULT_DATE_FORMAT = "%B %d, %Y"

# Analytics & Comments (set these in publishconf.py for production)
GOOGLE_ANALYTICS = None  # Set to your Google Analytics ID for tracking
DISQUS_SITENAME = None  # Enable comments if desired

# Theme
THEME = "rr-theme"
STATIC_PATHS = ["images"]
THEME_STATIC_PATHS = ["static"]

MARKDOWN = {
    "extension_configs": {
        "markdown.extensions.codehilite": {"css_class": "highlight"},
        "markdown.extensions.extra": {},
        "markdown.extensions.meta": {},
        "poem_markdown:PoemExtension": {},
    },
    "output_format": "html5",
}

# Dynamically extract current cache-busted asset name
TAILWIND_CSS = "tailwind.css"
manifest_path = "asset_manifest.json"
if os.path.exists(manifest_path):
    try:
        with open(manifest_path, "r") as f:
            TAILWIND_CSS = json.load(f).get("TAILWIND_CSS", "tailwind.css")
    except Exception:
        pass


def title_case_custom(title):
    # Use regex to handle apostrophes correctly
    # This regex will ensure that letters following apostrophes are not capitalized
    title = capwords(title)

    return title


def group_articles(articles):
    """Group articles by the first letter of their title and sort them alphabetically."""
    grouped = {}
    articles_to_ignore = {"the", "an", "a"}

    # Group articles by the first letter
    for article in articles:
        title = article.title
        words = title.split()

        # Determine the first letter to consider
        if len(words) > 1 and words[0].lower() in articles_to_ignore:
            # Ignore the first word if it's an article
            first_letter = words[1][0].upper() if len(words[1]) > 0 else "A"
        else:
            # Use the first letter of the first word
            first_letter = words[0][0].upper() if len(words) > 0 else "A"

        if first_letter not in grouped:
            grouped[first_letter] = []
        grouped[first_letter].append(article)

    # Sort the articles in each group alphabetically by title, ignoring articles
    for letter in grouped:
        grouped[letter].sort(
            key=lambda x: (
                "".join(x.title.split()[1:])
                if x.title.startswith(("A ", "An ", "The "))
                and len(x.title.split()) > 1
                else x.title
            )
        )

    # Create a sorted dictionary based on the keys (letters)
    sorted_grouped = {letter: grouped[letter] for letter in sorted(grouped.keys())}

    return sorted_grouped


def format_number(value):
    """Format a number with commas."""
    return f"{value:,}"


def get_article_urls(articles):
    """Return a list of article URLs."""
    return [article.url for article in articles]


JINJA_FILTERS = {
    "group_articles": group_articles,
    "ceil": ceil,
    "title_case_custom": title_case_custom,
    "get_article_urls": get_article_urls,
    "format_number": format_number,
}

# Make 'now' available in all templates
JINJA_GLOBALS = {
    "now": datetime.now(),
}


def sort_articles(generator):
    # Make total article count and all tags globally available to all templates
    generator.context["all_articles_count"] = len(generator.articles)
    generator.context["all_tags"] = sorted(generator.tags.items(), key=lambda x: str(x[0]))
    
    # Set up neighbor relationships based on the current (date-ordered) article list
    # WITHOUT sorting them - keep articles in their natural date order for main page display
    for i, article in enumerate(generator.articles):
        article.next_article = (
            generator.articles[i + 1] if i + 1 < len(generator.articles) else None
        )
        article.prev_article = generator.articles[i - 1] if i > 0 else None


# Connect the signal when pelicanconf is loaded
signals.article_generator_finalized.connect(sort_articles)
