from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from resume_cv.models import ResumeCvCategory, ResumeCvTemplate

# Each template is a self-contained HTML page plus the CSS that goes with it. GrapesJS loads `content` as the
# canvas and `style` as the stylesheet, so both can be edited in the builder. The wrapper id `resumecv-layout`
# is required: the builder reads its font-family to fill the font menu and writes the chosen font back to it.
EMERALD_CONTENT = """
<div id="resumecv-layout">
    <header style="border-bottom: 3px solid #0B6E4F; padding-bottom: 18px; margin-bottom: 26px;">
        <h1 style="margin: 0; font-size: 26pt; color: #0B6E4F;">Your Name</h1>
        <p style="margin: 6px 0 0; font-size: 12pt; color: #5B6B63;">Junior Django Developer</p>
        <p style="margin: 10px 0 0; font-size: 9.5pt; color: #5B6B63;">you@example.com &nbsp;&middot;&nbsp; +880 1X XXX XXXXX &nbsp;&middot;&nbsp; Dhaka, Bangladesh</p>
    </header>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 8px; font-size: 10pt; letter-spacing: 1.5px; text-transform: uppercase; color: #0B6E4F;">Profile</h2>
        <p style="margin: 0;">Write two or three lines about what you build and the kind of role you want. Keep it specific: the skills you use every day and one result you are proud of.</p>
    </section>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 10px; font-size: 10pt; letter-spacing: 1.5px; text-transform: uppercase; color: #0B6E4F;">Experience</h2>
        <h3 style="margin: 0; font-size: 11.5pt;">Job title &middot; Company name</h3>
        <p style="margin: 2px 0 6px; font-size: 9.5pt; color: #5B6B63;">Month Year &ndash; Present &middot; Dhaka</p>
        <ul style="margin: 0 0 14px 18px; padding: 0;">
            <li style="margin-bottom: 4px;">Describe one thing you built and the tools you used.</li>
            <li style="margin-bottom: 4px;">Describe a problem you solved and the result, with a number if you have one.</li>
            <li>Describe how you worked with the rest of the team.</li>
        </ul>
        <h3 style="margin: 0; font-size: 11.5pt;">Job title &middot; Company name</h3>
        <p style="margin: 2px 0 6px; font-size: 9.5pt; color: #5B6B63;">Month Year &ndash; Month Year &middot; Dhaka</p>
        <ul style="margin: 0 0 0 18px; padding: 0;">
            <li style="margin-bottom: 4px;">Describe your main responsibility.</li>
            <li>Describe a second responsibility or achievement.</li>
        </ul>
    </section>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 10px; font-size: 10pt; letter-spacing: 1.5px; text-transform: uppercase; color: #0B6E4F;">Education</h2>
        <h3 style="margin: 0; font-size: 11.5pt;">BSc in Computer Science</h3>
        <p style="margin: 2px 0 0; font-size: 9.5pt; color: #5B6B63;">University name &middot; 2021 &ndash; 2025</p>
    </section>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 8px; font-size: 10pt; letter-spacing: 1.5px; text-transform: uppercase; color: #0B6E4F;">Skills</h2>
        <p style="margin: 0;">Python &middot; Django &middot; SQL &middot; Git &middot; HTML &middot; CSS &middot; JavaScript</p>
    </section>
    <section>
        <h2 style="margin: 0 0 8px; font-size: 10pt; letter-spacing: 1.5px; text-transform: uppercase; color: #0B6E4F;">Projects</h2>
        <p style="margin: 0 0 8px;"><strong>Sondhan</strong> &mdash; a skill-first job board with employer dashboards, skill matching and a resume builder. Built the models, views and templates.</p>
        <p style="margin: 0;"><strong>Project name</strong> &mdash; one sentence about what it does and what you contributed.</p>
    </section>
</div>
"""

EMERALD_STYLE = """
#resumecv-layout {
    font-family: 'Arial';
    color: #14231C;
    font-size: 11pt;
    line-height: 1.55;
    padding: 56px;
    background-color: #ffffff;
}
#resumecv-layout h1, #resumecv-layout h2, #resumecv-layout h3 {
    font-weight: 700;
}
"""

SAFFRON_CONTENT = """
<div id="resumecv-layout">
    <header style="display: flex; gap: 22px; align-items: center; border-left: 8px solid #F4A300; padding: 6px 0 18px 22px; margin-bottom: 26px;">
        <div>
            <h1 style="margin: 0; font-size: 25pt; color: #14231C;">Your Name</h1>
            <p style="margin: 4px 0 0; font-size: 12pt; color: #0B6E4F;">Product Designer</p>
            <p style="margin: 8px 0 0; font-size: 9.5pt; color: #5B6B63;">you@example.com &nbsp;&middot;&nbsp; +880 1X XXX XXXXX &nbsp;&middot;&nbsp; portfolio.example.com</p>
        </div>
    </header>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 8px; font-size: 10pt; letter-spacing: 1.2px; text-transform: uppercase; color: #B37A00;">Summary</h2>
        <p style="margin: 0;">One short paragraph that says who you are, what you design and the kind of team you want to join.</p>
    </section>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 10px; font-size: 10pt; letter-spacing: 1.2px; text-transform: uppercase; color: #B37A00;">Experience</h2>
        <h3 style="margin: 0; font-size: 11.5pt;">Role &middot; Company</h3>
        <p style="margin: 2px 0 6px; font-size: 9.5pt; color: #5B6B63;">Month Year &ndash; Present</p>
        <p style="margin: 0 0 12px;">What you owned, who you worked with and the outcome. Two or three sentences is enough.</p>
        <h3 style="margin: 0; font-size: 11.5pt;">Role &middot; Company</h3>
        <p style="margin: 2px 0 6px; font-size: 9.5pt; color: #5B6B63;">Month Year &ndash; Month Year</p>
        <p style="margin: 0;">What you owned and the outcome.</p>
    </section>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 10px; font-size: 10pt; letter-spacing: 1.2px; text-transform: uppercase; color: #B37A00;">Education</h2>
        <p style="margin: 0;"><strong>BSc in Computer Science</strong><br>University name &middot; 2021 &ndash; 2025</p>
    </section>
    <section style="margin-bottom: 22px;">
        <h2 style="margin: 0 0 8px; font-size: 10pt; letter-spacing: 1.2px; text-transform: uppercase; color: #B37A00;">Skills</h2>
        <p style="margin: 0;">Figma &middot; Prototyping &middot; User research &middot; Design systems &middot; HTML &middot; CSS</p>
    </section>
    <section>
        <h2 style="margin: 0 0 8px; font-size: 10pt; letter-spacing: 1.2px; text-transform: uppercase; color: #B37A00;">Portfolio</h2>
        <p style="margin: 0;">Three short project notes: the problem, what you designed, and what changed for the user.</p>
    </section>
</div>
"""

SAFFRON_STYLE = """
#resumecv-layout {
    font-family: 'Arial';
    color: #14231C;
    font-size: 11pt;
    line-height: 1.55;
    padding: 52px;
    background-color: #ffffff;
}
#resumecv-layout h1, #resumecv-layout h2, #resumecv-layout h3 {
    font-weight: 700;
}
"""

INK_CONTENT = """
<div id="resumecv-layout">
    <header style="text-align: center; padding-bottom: 20px; margin-bottom: 24px; border-bottom: 1px solid #D5DDD7;">
        <h1 style="margin: 0; font-size: 24pt; letter-spacing: 3px; text-transform: uppercase; color: #14231C;">Your Name</h1>
        <p style="margin: 8px 0 0; font-size: 10.5pt; color: #5B6B63;">Data Analyst &nbsp;&middot;&nbsp; you@example.com &nbsp;&middot;&nbsp; +880 1X XXX XXXXX</p>
    </header>
    <section style="margin-bottom: 20px;">
        <h2 style="margin: 0 0 6px; font-size: 9.5pt; letter-spacing: 2px; text-transform: uppercase; color: #14231C;">Profile</h2>
        <p style="margin: 0;">Two lines about the data work you do and the decisions you help people make.</p>
    </section>
    <section style="margin-bottom: 20px;">
        <h2 style="margin: 0 0 8px; font-size: 9.5pt; letter-spacing: 2px; text-transform: uppercase; color: #14231C;">Experience</h2>
        <p style="margin: 0 0 4px;"><strong>Job title, Company</strong> &nbsp;&mdash;&nbsp; <span style="color: #5B6B63;">Month Year to Present</span></p>
        <ul style="margin: 0 0 12px 18px; padding: 0;">
            <li style="margin-bottom: 3px;">One result with a number in it.</li>
            <li>One responsibility and the tools you used.</li>
        </ul>
        <p style="margin: 0 0 4px;"><strong>Job title, Company</strong> &nbsp;&mdash;&nbsp; <span style="color: #5B6B63;">Month Year to Month Year</span></p>
        <ul style="margin: 0 0 0 18px; padding: 0;">
            <li>One result.</li>
        </ul>
    </section>
    <section style="margin-bottom: 20px;">
        <h2 style="margin: 0 0 6px; font-size: 9.5pt; letter-spacing: 2px; text-transform: uppercase; color: #14231C;">Education</h2>
        <p style="margin: 0;"><strong>BSc in Computer Science</strong>, University name &mdash; 2021 to 2025</p>
    </section>
    <section style="margin-bottom: 20px;">
        <h2 style="margin: 0 0 6px; font-size: 9.5pt; letter-spacing: 2px; text-transform: uppercase; color: #14231C;">Skills</h2>
        <p style="margin: 0;">SQL &middot; Excel &middot; Python &middot; Power BI &middot; Data cleaning &middot; Reporting</p>
    </section>
    <section>
        <h2 style="margin: 0 0 6px; font-size: 9.5pt; letter-spacing: 2px; text-transform: uppercase; color: #14231C;">References</h2>
        <p style="margin: 0;">Available on request.</p>
    </section>
</div>
"""

INK_STYLE = """
#resumecv-layout {
    font-family: 'Georgia';
    color: #14231C;
    font-size: 11pt;
    line-height: 1.6;
    padding: 58px;
    background-color: #ffffff;
}
#resumecv-layout h1, #resumecv-layout h2, #resumecv-layout h3 {
    font-weight: 700;
}
"""

CATEGORIES = [
    ("Professional", "#0B6E4F"),
    ("Creative", "#F4A300"),
    ("Minimal", "#14231C"),
]

TEMPLATES = [
    {
        "name": "Emerald classic",
        "category": "Professional",
        "content": EMERALD_CONTENT,
        "style": EMERALD_STYLE,
        "accent": (11, 110, 79),
        "layout": "top",
    },
    {
        "name": "Saffron sidebar",
        "category": "Creative",
        "content": SAFFRON_CONTENT,
        "style": SAFFRON_STYLE,
        "accent": (244, 163, 0),
        "layout": "side",
    },
    {
        "name": "Minimal ink",
        "category": "Minimal",
        "content": INK_CONTENT,
        "style": INK_STYLE,
        "accent": (20, 35, 28),
        "layout": "centered",
    },
]


def make_thumbnail(accent, layout):
    """Draw a small, text-free preview of a CV page so the template grid looks finished on every machine."""
    from PIL import Image, ImageDraw

    width, height = 420, 560
    image = Image.new("RGB", (width, height), "#F6F4EC")
    draw = ImageDraw.Draw(image)
    page = (24, 20, width - 24, height - 20)
    draw.rectangle(page, fill="#FFFFFF", outline="#D5DDD7")

    left, top, right, _ = page
    if layout == "side":
        draw.rectangle((left, top, left + 10, height - 20), fill=accent)
        x = left + 34
    else:
        x = left + 28

    if layout == "centered":
        draw.rectangle((x + 60, top + 34, right - 88, top + 48), fill=accent)
        draw.rectangle((x + 100, top + 58, right - 128, top + 66), fill="#D5DDD7")
        y = top + 100
    else:
        if layout == "top":
            draw.rectangle((left, top, right, top + 8), fill=accent)
        draw.rectangle((x, top + 36, x + 210, top + 52), fill=accent)
        draw.rectangle((x, top + 62, x + 150, top + 70), fill="#B8C4BD")
        y = top + 100

    for section in range(4):
        draw.rectangle((x, y, x + 90, y + 8), fill=accent)
        y += 18
        for line in range(3 if section < 3 else 2):
            end = right - 40 if line % 3 else right - 110
            draw.rectangle((x, y, end, y + 5), fill="#D5DDD7")
            y += 12
        y += 20

    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Create the three built-in resume templates (with preview thumbnails) used by the resume builder."

    @transaction.atomic
    def handle(self, *args, **options):
        categories = {
            name: ResumeCvCategory.objects.get_or_create(name=name, defaults={"color": color})[0]
            for name, color in CATEGORIES
        }

        created = 0
        for spec in TEMPLATES:
            template, was_created = ResumeCvTemplate.objects.get_or_create(
                name=spec["name"],
                defaults={
                    "category": categories[spec["category"]],
                    "content": spec["content"].strip(),
                    "style": spec["style"].strip(),
                    "active": True,
                    "is_premium": False,
                },
            )
            if was_created:
                created += 1
            if not template.thumbnail:
                template.thumbnail.save(
                    f"{spec['name'].lower().replace(' ', '-')}.png",
                    ContentFile(make_thumbnail(spec["accent"], spec["layout"])),
                    save=True,
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Resume templates ready: {len(TEMPLATES)} active templates, {created} newly created."
            )
        )
