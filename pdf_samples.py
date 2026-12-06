"""Placeholder report text used only to preview the PDF design (/pdf-sample/...)."""

_P1 = ("This is sample text standing in for the real report, so the layout can be judged with a realistic amount of writing. "
       "In a real Blueprint this paragraph speaks directly to the reader about a specific placement in her chart, naming the sign, "
       "the house and the exact aspect with its orb, and explaining what it means in her day to day life.")
_P2 = ("A second paragraph shows how longer passages flow across the page. **Bold phrases** stand out for the key insight, "
       "and *italic phrases* soften a reflective aside. The real text is written fresh for every chart, so the length of each "
       "section will vary from reader to reader.")
_P3 = ("A shorter closing paragraph rounds off the section and leads into the next one.")


def _section(title, sub=True):
    body = f"## {title}\n\n{_P1}\n\n{_P2}\n\n"
    if sub:
        body += f"**A closer look**\n\n{_P1}\n\n{_P3}\n\n"
    return body


LOVE_SAMPLE = (
    "## Your Love Signature\n\n"
    "This opening paragraph is sample text. In the real report it is four to five sentences that capture the single most "
    "surprising truth about how this reader loves, set large on its own page as the first thing she reads.\n\n"
    + _section("How You Love: Venus")
    + _section("What You Desire: Mars")
    + _section("What You Need to Feel Safe: The Moon")
    + _section("The 5th House: Romance, Play, and How You Date", sub=False)
    + _section("The Partner You Seek: 7th House")
    + _section("The Pattern You Keep Repeating")
    + _section("What Happens When Love Goes Deep: 8th House", sub=False)
    + _section("Your Love Language From the Chart")
    + "## A Message From Your Chart\n\n"
      "This is sample text for the closing message, written as if the chart itself is speaking. In the real report it names the "
      "tightest aspect in the chart and says the thing the whole report has been building toward, in one paragraph of five to "
      "eight sentences that ends on an invitation rather than a conclusion.\n\n"
    + "## Your First Three Steps\n\n"
      "**Step one**\n\n" + _P3 + " " + _P3 + "\n\n"
      "**Step two**\n\n" + _P3 + " " + _P3 + "\n\n"
      "**Step three**\n\n" + _P3 + " " + _P3 + "\n\n"
)

SAMPLES = {"love": LOVE_SAMPLE}
