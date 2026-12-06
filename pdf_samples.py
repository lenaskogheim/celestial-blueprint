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


def _sub(title):
    return f"### {title}\n\n{_P1}\n\n{_P3}\n\n"


def _closing(message_title, steps_title, steps):
    out = (f"## {message_title}\n\n"
           "This is sample text for the closing message, written as if the chart itself is speaking. In the real report it "
           "says the thing the whole report has been building toward, in one paragraph that ends on an invitation.\n\n"
           f"## {steps_title}\n\n")
    for s in steps:
        out += f"### {s}\n\n{_P3} {_P3}\n\n"
    return out


PURPOSE_SAMPLE = (
    "## Your Soul's Signature\n\n"
    "This opening paragraph is sample text. In the real report it captures the core of this reader's purpose in a few "
    "sentences, set large as the first thing she reads.\n\n"
    + _section("Your IC, Where You Come From", sub=False)
    + _section("Your Life Purpose", sub=False)
    + "## Your Career Path & Calling\n\n" + _P1 + "\n\n"
    + _sub("The 10th House: Your Vocation") + _sub("The 6th House: Your Daily Work")
    + _sub("The 2nd House: Money and Values") + _sub("The MC: Your Public Reputation")
    + "## Careers That Fit Your Chart\n\n" + _P1 + "\n\n" + _sub("Sample career one") + _sub("Sample career two")
    + "## Your Unique Gifts\n\n" + _P2 + "\n\n" + _sub("Gift One: A sample gift title") + _sub("Gift Two: A sample gift title")
    + "## Your Greatest Challenges\n\n" + _P2 + "\n\n" + _sub("Challenge One: A sample pattern") + _sub("Challenge Two: A sample pattern")
    + "## Your Business & Personal Brand Blueprint\n\n" + _P3 + "\n\n"
    + _sub("Brand Identity & Aesthetic") + _sub("Content Style & Voice") + _sub("Platform Fit")
    + _closing("A Message From Your Chart", "Your First Three Steps",
               ["Step One: A sample action", "Step Two: A sample action", "Step Three: A sample action"])
)

SHADOW_SAMPLE = (
    "## Your Shadow Signature\n\n"
    "This opening paragraph is sample text. In the real report it names the shadow this reader carries in a few "
    "sentences, set large as the first thing she reads.\n\n"
    + _section("The Wound: Chiron")
    + _section("The Pattern: South Node & Saturn")
    + _section("The Hidden Room: The 12th House", sub=False)
    + _section("The Transformer: Pluto")
    + _section("How Your Shadow Speaks", sub=False)
    + _section("The Hidden Gift")
    + _closing("A Message From Your Shadow", "Your Integration Practices",
               ["The Internal Practice", "The Somatic Practice", "The Relational Practice"])
)

SAMPLES = {"love": LOVE_SAMPLE, "purpose": PURPOSE_SAMPLE, "shadow": SHADOW_SAMPLE}
