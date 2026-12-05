"""Color palette for the terminal UI."""

from textual.theme import Theme

PALETTE = Theme(
    name="what-to-do-dark",
    primary="#70c1b3",
    secondary="#8293a3",
    accent="#70c1b3",
    foreground="#d7e0e8",
    background="#0b0f14",
    surface="#111820",
    panel="#111820",
    dark=True,
    variables={
        "bg": "#0b0f14",
        "panel": "#111820",
        "input-bg": "#0b0f14",
        "button-bg": "#1b2632",
        "selection": "#263545",
        "border": "#344452",
        "fg": "#d7e0e8",
        "muted": "#8293a3",
        "accent": "#70c1b3",
    },
)
