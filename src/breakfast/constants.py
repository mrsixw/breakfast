"""Project-wide constant definitions and data payloads."""

__all__ = [
    "BREAKFAST_ITEMS",
    "CACHE_DIR_ENV_VAR",
    "CACHE_DISABLED_ENV_VAR",
    "CACHE_KEY_HEX_CHARS",
    "CACHE_SCHEMA_DIR",
    "CAKE_RECIPES",
    "COLUMN_DISPLAY_NAMES",
    "DEFAULT_CACHE_TTL",
    "DEFAULT_FETCH_STATE",
    "DIWALI",
    "DROPPABLE_COLUMNS",
    "EID_AL_ADHA",
    "EID_AL_FITR",
    "GHOST_AUTHOR",
    "GITHUB_API_URL",
    "GITHUB_GRAPHQL_URL",
    "HANUKKAH_START",
    "HEADER_STYLES",
    "HEADER_STYLE_CHOICES",
    "HOLI_DATES",
    "HOLI_RAINBOW",
    "LEGACY_CACHE_PREFIXES",
    "LEGENDARY_AGE_THRESHOLD_DAYS",
    "LEGENDARY_COMMENT_THRESHOLD",
    "LEGENDARY_EMOJI",
    "MAX_GRAPHQL_ERROR_MESSAGE_LENGTH",
    "MAX_GRAPHQL_ERROR_TYPES",
    "MAX_RETRIES",
    "MAX_STORED_GRAPHQL_ERRORS",
    "MID_AUTUMN",
    "PASSOVER_START",
    "PIZZA_RECIPES",
    "PRIDE_RAINBOW",
    "PROGRESS_HEARTBEAT_SECONDS",
    "REPOSITORY_NAMES_CACHE_TTL",
    "REQUEST_TIMEOUT",
    "RETRY_EMOJI",
    "RETRY_STATUSES",
    "REVIEW_BATCH_PAGE_SIZE",
    "REVIEW_BATCH_SIZE",
    "ROSH_HASHANAH",
    "SEARCH_EARLIEST_CREATED",
    "SEARCH_MAX_REPO_QUERIES",
    "SEARCH_PAGE_SIZE",
    "SEARCH_REPOS_PER_QUERY",
    "SEARCH_RESULT_LIMIT",
    "SEARCH_SLICE_TARGET",
    "SEARCH_WORKERS",
    "SEASONAL_PALETTES",
    "SECONDARY_RATE_LIMIT_DEFAULT_WAIT",
    "SUKKOT_START",
    "TTL_SUFFIX_MAP",
    "USER_LOGIN_CACHE_FILE",
]

# ── GitHub API Configuration ───────────────────────────────────────────────

# What GitHub shows in place of a deleted account. The REST payload sends
# ``"user": null`` once the account is gone; the web UI calls it "ghost", and
# https://github.com/ghost is a real page explaining why.
GHOST_AUTHOR = {"login": "ghost", "html_url": "https://github.com/ghost"}

# The --fetch-state used when neither the flag nor the config key sets one.
DEFAULT_FETCH_STATE = "open"

GITHUB_API_URL = "https://api.github.com"
GITHUB_GRAPHQL_URL = "https://api.github.com/graphql"

MAX_GRAPHQL_ERROR_TYPES = 3
MAX_GRAPHQL_ERROR_MESSAGE_LENGTH = 120
MAX_STORED_GRAPHQL_ERRORS = 10
MAX_RETRIES = 3
RETRY_STATUSES = {502, 503, 504}
REQUEST_TIMEOUT = (5, 30)
# A retried request is shown on the progress line rather than announced in a
# sentence: a transient 502 can happen several times a run, and the point is
# that the wait is deliberate, not that the user must read about it. Not the
# hourglass, which already labels a pending approval in the table.
RETRY_EMOJI = "🔁"
# Progress is normally one emoji per finished unit of work, but a unit can be a
# GraphQL batch covering REVIEW_BATCH_SIZE PRs, and a 502 plus its backoff can
# hold one of those open for the better part of a minute. The heartbeat is the
# floor underneath that: however slow a single request is, the line keeps moving.
PROGRESS_HEARTBEAT_SECONDS = 2.0
# PR discovery uses GraphQL search. Pages within one search must be fetched in
# order, so a result set over SEARCH_SLICE_TARGET is split into `created:`
# ranges, starting from SEARCH_EARLIEST_CREATED (before GitHub launched), that
# are fetched SEARCH_WORKERS at a time. Splitting also keeps every range under
# SEARCH_RESULT_LIMIT, the most GitHub serves for any one search.
SEARCH_PAGE_SIZE = 100
SEARCH_RESULT_LIMIT = 1000
SEARCH_SLICE_TARGET = 300
SEARCH_WORKERS = 4
# With repo filters, matching repositories are searched SEARCH_REPOS_PER_QUERY
# at a time via repo: terms. Past SEARCH_MAX_REPO_QUERIES such searches, one
# probe fetches the owner's PR count and the whole owner is searched instead if
# that takes fewer requests.
SEARCH_REPOS_PER_QUERY = 20
SEARCH_MAX_REPO_QUERIES = 10
# GitHub's guidance for a secondary rate limit without a retry-after header:
# wait at least one minute before retrying.
SECONDARY_RATE_LIMIT_DEFAULT_WAIT = 60
SEARCH_EARLIEST_CREATED = "2007-01-01T00:00:00+00:00"

# Approval lookups ask about REVIEW_BATCH_SIZE PRs per GraphQL request, each
# with up to REVIEW_BATCH_PAGE_SIZE reviews; PRs with more use the REST path.
REVIEW_BATCH_SIZE = 50
REVIEW_BATCH_PAGE_SIZE = 100

# ── Cache Configuration ────────────────────────────────────────────────────

DEFAULT_CACHE_TTL = 300
# Repository names change rarely; see cache.RepositoryNamesCache.
REPOSITORY_NAMES_CACHE_TTL = 24 * 60 * 60
CACHE_DIR_ENV_VAR = "BREAKFAST_CACHE_DIR"
CACHE_DISABLED_ENV_VAR = "BREAKFAST_NO_CACHE"
# Cache keys and the token keys in user.json are this many hex characters of
# a SHA-256, so the inputs (and the token) never appear in a file name or file.
CACHE_KEY_HEX_CHARS = 16
USER_LOGIN_CACHE_FILE = "user.json"
# PR data lives in this subdirectory, keyed per token (#523). Bump it when the
# layout changes again, and teach cache.migrate_legacy_cache the old one.
CACHE_SCHEMA_DIR = "v2"
# The prefixes of the unscoped PR-data files written before CACHE_SCHEMA_DIR.
LEGACY_CACHE_PREFIXES = ("prs", "graphql", "pr_repo", "repos")
TTL_SUFFIX_MAP = {"s": 1, "m": 60, "h": 3600}

# ── Legendary PRs & Table Rendering ────────────────────────────────────────

LEGENDARY_COMMENT_THRESHOLD = 100
LEGENDARY_AGE_THRESHOLD_DAYS = 30
LEGENDARY_EMOJI = "⚔️"

COLUMN_DISPLAY_NAMES: dict[str, str] = {
    "org": "Org",
    "repo": "Repo",
    "title": "PR Title",
    "author": "Author",
    "state": "State",
    "files": "Files",
    "commits": "Commits",
    "diff": "+/-",
    "comments": "Comments",
    "age": "Age",
    "checks": "Checks",
    "approvals": "Approved",
    "head-branch": "Head Branch",
    "base-branch": "Base Branch",
    "reviewers": "Reviewers",
    "labels": "Labels",
    "mergeable": "Mergeable?",
    "link": "Link",
}

# Header presets for --header-style. Keys are canonical display names; values are
# the header actually printed. "full" is the identity and so has no entry here.
# The fitter's own late renames (Comments -> Cmt, Approved -> Apr, Mergeable? ->
# Mrg) are included so a styled table still matches DROPPABLE_COLUMNS.
HEADER_STYLES: dict[str, dict[str, str]] = {
    "short": {
        "Org": "Org",
        "Repo": "Repo",
        "PR Title": "Title",
        "Author": "Author",
        "State": "St",
        "Files": "Fls",
        "Commits": "Cmt",
        "+/-": "+/-",
        "Comments": "Cnv",
        "Age": "Age",
        "Checks": "Chk",
        "Approved": "Apr",
        "Head Branch": "Head",
        "Base Branch": "Base",
        "Reviewers": "Rev",
        "Labels": "Lbl",
        "Mergeable?": "Mrg",
        "Link": "Link",
    },
    "emoji": {
        "Org": "🏢",
        "Repo": "📦",
        "PR Title": "📝",
        "Author": "👤",
        "State": "🚩",
        "Files": "📄",
        "Commits": "🔨",
        "+/-": "➕➖",
        "Comments": "💬",
        "Age": "⏳",
        "Checks": "🚦",
        "Approved": "👍",
        "Head Branch": "🌿",
        "Base Branch": "🎯",
        "Reviewers": "👀",
        "Labels": "🏷️",
        "Mergeable?": "🔀",
        "Link": "🔗",
    },
    "short_emoji": {
        "Org": "🏢 Org",
        "Repo": "📦 Repo",
        "PR Title": "📝 Title",
        "Author": "👤 Author",
        "State": "🚩 St",
        "Files": "📄 Fls",
        "Commits": "🔨 Cmt",
        "+/-": "➕➖",
        "Comments": "💬 Cnv",
        "Age": "⏳ Age",
        "Checks": "🚦 Chk",
        "Approved": "👍 Apr",
        "Head Branch": "🌿 Head",
        "Base Branch": "🎯 Base",
        "Reviewers": "👀 Rev",
        "Labels": "🏷️ Lbl",
        "Mergeable?": "🔀 Mrg",
        "Link": "🔗 Link",
    },
}

HEADER_STYLE_CHOICES = ["full", "short", "emoji", "short_emoji"]

DROPPABLE_COLUMNS = [
    "State",
    "Commits",
    "Files",
    "+/-",
    "Cmt",
    "Comments",
    "Age",
    "Checks",
    "Apr",
    "Approved",
    "Reviewers",
    "Labels",
    "Head Branch",
    "Base Branch",
    "Mrg",
    "Mergeable?",
]

# ── UI & Theming ───────────────────────────────────────────────────────────

SEASONAL_PALETTES = {
    "purple": "\033[38;5;141m",  # January (Steve's birthday month 🎂)
    "yellow": "\033[38;5;226m",  # Easter
    "orange": "\033[38;5;208m",  # Halloween 🎃
    "red_white": "\033[38;5;203m",  # Christmas 🎄 (candy-cane red)
    "green": "\033[32m",
    "red": "\033[31m",
    "pink": "\033[38;5;218m",
    "lny": "\033[38;5;196m",
    "blue": "\033[38;5;75m",
    "spring_green": "\033[38;5;120m",
    "gold": "\033[38;5;220m",
}

# Pride Month 🏳️‍🌈 rainbow: one colour per row, cycling by PR number.
PRIDE_RAINBOW = [
    "\033[31m",  # red
    "\033[38;5;208m",  # orange
    "\033[38;5;226m",  # yellow
    "\033[32m",  # green
    "\033[38;5;63m",  # blue
    "\033[38;5;141m",  # purple
]

# Holi rainbow: a burst of festival colours for the Festival of Colours 🎨
HOLI_RAINBOW = [
    "\033[38;5;218m",  # pink
    "\033[38;5;226m",  # yellow
    "\033[32m",  # green
    "\033[38;5;208m",  # orange
    "\033[38;5;141m",  # purple
    "\033[38;5;75m",  # blue
]

BREAKFAST_ITEMS = [
    "☕️",
    "🥐",
    "🥞",
    "🍳",
    "🥓",
    "🥯",
    "🍩",
    "🍪",
    "🥛",
    "🍵",
    "🍎",
    "🍌",
    "🍉",
    "🍇",
    "🍓",
    "🍒",
    "🍑",
    "🍍",
    "🥖",
    "🥨",
    "🥯",
    "🥞",
    "🧇",
    "🧀",
    "🍗",
    "🥩",
    "🥓",
    "🍔",
    "🍟",
    "🍕",
    "🌭",
    "🥪",
    "🌮",
    "🌯",
    "🥙",
]

# ── Holiday Date Tables (2024–2045) ────────────────────────────────────────

DIWALI: dict[int, tuple[int, int]] = {
    2024: (11, 1),
    2025: (10, 20),
    2026: (11, 8),
    2027: (10, 29),
    2028: (10, 17),
    2029: (11, 5),
    2030: (10, 26),
    2031: (11, 14),
    2032: (11, 2),
    2033: (10, 22),
    2034: (11, 11),
    2035: (11, 1),
    2036: (10, 19),
    2037: (11, 7),
    2038: (10, 28),
    2039: (10, 18),
    2040: (11, 4),
    2041: (10, 24),
    2042: (11, 13),
    2043: (11, 3),
    2044: (10, 21),
    2045: (11, 9),
}

EID_AL_ADHA: dict[int, tuple[int, int]] = {
    2024: (6, 16),
    2025: (6, 6),
    2026: (5, 26),
    2027: (5, 16),
    2028: (5, 4),
    2029: (4, 24),
    2030: (4, 13),
    2031: (4, 2),
    2032: (3, 22),
    2033: (3, 11),
    2034: (3, 1),
    2035: (2, 18),
    2036: (2, 7),
    2037: (1, 26),
    2038: (1, 16),
    2039: (12, 26),
    2040: (12, 14),
    2041: (12, 4),
    2042: (11, 23),
    2043: (11, 13),
    2044: (11, 1),
    2045: (10, 22),
}

EID_AL_FITR: dict[int, tuple[int, int]] = {
    2024: (4, 10),
    2025: (3, 30),
    2026: (3, 20),
    2027: (3, 9),
    2028: (2, 26),
    2029: (2, 15),
    2030: (2, 4),
    2031: (1, 24),
    2032: (1, 13),
    2033: (1, 2),
    2034: (12, 11),
    2035: (11, 30),
    2036: (11, 19),
    2037: (11, 8),
    2038: (10, 28),
    2039: (10, 17),
    2040: (10, 6),
    2041: (9, 25),
    2042: (9, 14),
    2043: (9, 4),
    2044: (8, 23),
    2045: (8, 12),
}

HANUKKAH_START: dict[int, tuple[int, int]] = {
    2024: (12, 25),
    2025: (12, 14),
    2026: (12, 4),
    2027: (12, 24),
    2028: (12, 12),
    2029: (12, 1),
    2030: (12, 20),
    2031: (12, 9),
    2032: (11, 27),
    2033: (12, 16),
    2034: (12, 5),
    2035: (12, 25),
    2036: (12, 13),
    2037: (12, 2),
    2038: (12, 22),
    2039: (12, 11),
    2040: (11, 29),
    2041: (12, 18),
    2042: (12, 8),
    2043: (12, 27),
    2044: (12, 15),
    2045: (12, 5),
}

HOLI_DATES: dict[int, tuple[int, int]] = {
    2024: (3, 25),
    2025: (3, 14),
    2026: (3, 3),
    2027: (3, 22),
    2028: (3, 11),
    2029: (3, 1),
    2030: (3, 20),
    2031: (3, 10),
    2032: (2, 27),
    2033: (3, 17),
    2034: (3, 7),
    2035: (3, 26),
    2036: (3, 14),
    2037: (3, 4),
    2038: (3, 23),
    2039: (3, 13),
    2040: (3, 1),
    2041: (3, 19),
    2042: (3, 8),
    2043: (3, 28),
    2044: (3, 16),
    2045: (3, 5),
}

MID_AUTUMN: dict[int, tuple[int, int]] = {
    2024: (9, 17),
    2025: (10, 6),
    2026: (9, 25),
    2027: (9, 15),
    2028: (10, 3),
    2029: (9, 22),
    2030: (9, 12),
    2031: (10, 1),
    2032: (9, 19),
    2033: (9, 8),
    2034: (9, 27),
    2035: (9, 16),
    2036: (10, 4),
    2037: (9, 24),
    2038: (9, 13),
    2039: (10, 2),
    2040: (9, 20),
    2041: (9, 9),
    2042: (9, 28),
    2043: (9, 17),
    2044: (10, 5),
    2045: (9, 24),
}

PASSOVER_START: dict[int, tuple[int, int]] = {
    2024: (4, 22),
    2025: (4, 12),
    2026: (4, 1),
    2027: (4, 21),
    2028: (4, 10),
    2029: (3, 29),
    2030: (4, 17),
    2031: (4, 7),
    2032: (3, 27),
    2033: (4, 14),
    2034: (4, 3),
    2035: (4, 23),
    2036: (4, 11),
    2037: (4, 1),
    2038: (4, 20),
    2039: (4, 9),
    2040: (3, 29),
    2041: (4, 16),
    2042: (4, 6),
    2043: (4, 25),
    2044: (4, 13),
    2045: (4, 3),
}

ROSH_HASHANAH: dict[int, tuple[int, int]] = {
    2024: (10, 2),
    2025: (9, 22),
    2026: (9, 11),
    2027: (10, 1),
    2028: (9, 20),
    2029: (9, 9),
    2030: (9, 27),
    2031: (9, 18),
    2032: (9, 5),
    2033: (9, 24),
    2034: (9, 14),
    2035: (10, 3),
    2036: (9, 21),
    2037: (9, 10),
    2038: (9, 29),
    2039: (9, 19),
    2040: (9, 7),
    2041: (9, 25),
    2042: (9, 15),
    2043: (10, 4),
    2044: (9, 22),
    2045: (9, 12),
}

SUKKOT_START: dict[int, tuple[int, int]] = {
    2024: (10, 16),
    2025: (10, 6),
    2026: (9, 25),
    2027: (10, 15),
    2028: (10, 4),
    2029: (9, 23),
    2030: (10, 12),
    2031: (10, 1),
    2032: (9, 19),
    2033: (10, 8),
    2034: (9, 28),
    2035: (10, 17),
    2036: (10, 4),
    2037: (9, 24),
    2038: (10, 13),
    2039: (10, 3),
    2040: (9, 21),
    2041: (10, 10),
    2042: (9, 30),
    2043: (10, 18),
    2044: (10, 5),
    2045: (9, 25),
}

# ── Pizza Easter Egg Recipes ───────────────────────────────────────────────

PIZZA_RECIPES = [
    {
        "title": "Kenji's Foolproof Cast Iron Pan Pizza",
        "style": "Pan Pizza (Crispy & Fried Bottom Crust)",
        "dough": (
            "400g bread flour, 275g water (68%), 8g salt, 4g instant yeast, "
            "8g olive oil. Mix, ferment 12-24h, stretch in well-oiled 10-inch "
            "cast iron skillet, proof 2h."
        ),
        "toppings": (
            "Crushed San Marzano tomatoes seasoned with salt & oregano, "
            "low-moisture mozzarella spread edge-to-edge touching the skillet "
            "walls, fresh basil."
        ),
        "bake": (
            "550°F (290°C) on the bottom oven rack for 12-15 min until bubbly "
            "on top and golden-brown on the bottom."
        ),
        "tip": (
            "Spread cheese all the way to the skillet wall for a crispy, "
            "caramelized frico crust!"
        ),
    },
    {
        "title": "Detroit-Style Crispy Edge Pan Pizza",
        "style": "Detroit Square (Frico Crown & Red Top Stripes)",
        "dough": (
            "300g bread flour, 220g warm water (73%), 6g salt, 4g yeast. Mix, "
            "rest, dimple into heavily buttered/oiled pan, proof 2-3h until airy."
        ),
        "toppings": (
            "Cubed Wisconsin brick cheese (or 50/50 Monterey Jack and mozzarella) "
            "pushed right against the pan edges. Warm seasoned tomato sauce "
            "ladled in 2 racing stripes on top."
        ),
        "bake": (
            "500°F (260°C) for 15 min until the cheese edges are deep "
            "golden-brown and sizzling."
        ),
        "tip": (
            "Sauce goes ON TOP of the cheese (racing stripes) to keep the crust "
            "super airy and crisp."
        ),
    },
    {
        "title": "Classic Neapolitan Skillet-Broiler Pizza",
        "style": "Neapolitan (Leopard-Spotted, High-Heat Hack)",
        "dough": (
            "250g '00' flour, 160g cold water (65%), 5g sea salt, 1g instant "
            "yeast. Cold ferment in fridge for 24-48h."
        ),
        "toppings": (
            "Hand-crushed San Marzano tomatoes, torn fresh mozzarella "
            "(thoroughly drained), fresh basil leaves, extra virgin olive oil drizzle."
        ),
        "bake": (
            "Heat dry cast iron skillet screaming hot on stovetop. Drop stretched "
            "dough in, top quickly. Once bottom chars (~90s), transfer directly "
            "under high oven broiler for 2 min."
        ),
        "tip": (
            "Dry your fresh mozzarella with paper towels before topping to "
            "prevent sogginess under the broiler."
        ),
    },
    {
        "title": "New York-Style Foldable Thin Crust",
        "style": "NY Street Slice (Crisp Undercarriage, Foldable)",
        "dough": (
            "350g bread flour, 230g water (65%), 7g salt, 4g yeast, 5g sugar "
            "(for oven browning), 10g olive oil. Cold ferment 48-72h."
        ),
        "toppings": (
            "Lightly simmered tomato sauce with garlic and oregano, shredded "
            "whole-milk low-moisture mozzarella, grated Pecorino Romano."
        ),
        "bake": (
            "550°F (290°C) on a preheated pizza steel or stone (preheat 1h) for "
            "6-8 min until blistered and bubbly."
        ),
        "tip": (
            "A pizza steel transfers heat 3x faster than a ceramic stone, "
            "giving you authentic NY blistered crust."
        ),
    },
]

# ── Cake Easter Egg Recipes ────────────────────────────────────────────────

CAKE_RECIPES = [
    {
        "title": "Ultimate Rich & Fudgy Chocolate Cake",
        "style": "Double Chocolate Layer Cake (Rich, Moist & Fudgy)",
        "batter": (
            "250g plain flour, 300g caster sugar, 75g cocoa powder, 1.5 tsp "
            "baking powder, 1.5 tsp bicarb, 2 eggs, 250ml milk, 125ml oil, "
            "250ml freshly brewed hot coffee. Whisk dry, add wet, pour thin "
            "batter into tins."
        ),
        "frosting": (
            "200g dark chocolate melted with 200ml double cream and 50g "
            "butter into a glossy ganache."
        ),
        "bake": (
            "350°F (180°C) in two 8-inch greased sandwich tins for 25-30 min "
            "until a skewer comes out clean."
        ),
        "tip": (
            "Hot coffee blooms the cocoa powder for an intensely deep chocolate "
            "flavor without tasting like coffee!"
        ),
    },
    {
        "title": "Classic British Victoria Sponge Cake",
        "style": "Traditional Layer Sponge (Light & Fluffy)",
        "batter": (
            "200g softened butter, 200g caster sugar, 4 eggs, 200g self-raising "
            "flour, 1 tsp vanilla extract, 1-2 tbsp milk. Beat butter & sugar "
            "pale, beat in eggs, fold flour gently."
        ),
        "frosting": (
            "Generous layer of raspberry jam and freshly whipped double cream "
            "with vanilla and a dust of icing sugar."
        ),
        "bake": (
            "375°F (190°C) in two 8-inch tins for 20 min until golden and springy."
        ),
        "tip": (
            "Don't open the oven door for the first 15 minutes to keep the sponge "
            "from sinking in the centre."
        ),
    },
    {
        "title": "Spiced Carrot & Walnut Cake",
        "style": "Moist Spiced Cake (Silky Cream Cheese Frosting)",
        "batter": (
            "250g grated carrots, 250g self-raising flour, 2 tsp cinnamon, "
            "200g light brown sugar, 150ml vegetable oil, 4 eggs, 75g chopped "
            "walnuts. Whisk oil, sugar, eggs, fold flour, carrots & nuts."
        ),
        "frosting": (
            "100g softened butter, 200g cream cheese, 300g icing sugar, 1 tsp "
            "vanilla extract beaten smooth."
        ),
        "bake": (
            "350°F (180°C) in an 8-inch round cake tin for 45-50 min until "
            "golden and firm."
        ),
        "tip": (
            "Ensure the cake is completely cooled before frosting or the cream "
            "cheese icing will melt!"
        ),
    },
]
