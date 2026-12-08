"""Page content for the CCPAA site (version 6).

The consumer guides that repeated the practice areas on Dan LeBel's firm website were removed in
version 6, along with the rights finder and the CARS Act and lemon law explainers. Earlier versions are
kept in the backup folders. Plain language, no em dashes.
"""

HELP = {
    # The site links only to its own pages. The State Bar is named, with its phone number (tap to call).
    "lrs": ("State Bar of California certified lawyer referral services", "866-442-2529", "tel:+18664422529"),
}

DIRECTORY = "Consumer Protection Attorney Directory"

# California consumer law milestones (verified November 2026). kind: "added" or "changed"
TIMELINE = [
    ("1970", "added", "Song-Beverly Consumer Warranty Act",
     "Requires manufacturers to honor their written warranties. It took effect in March 1971."),
    ("1970", "added", "Consumers Legal Remedies Act",
     "Bans a list of deceptive practices in consumer sales and lets consumers sue for damages and fees."),
    ("1977", "added", "Rosenthal Fair Debt Collection Practices Act",
     "Holds original creditors, not just collection agencies, to fair collection rules."),
    ("1977", "added", "Unfair Competition Law",
     "Moved into Business and Professions Code &sect; 17200, building on a statute that dates to 1872."),
    ("1982", "added", "Tanner Consumer Protection Act",
     "Helps new-car buyers show a manufacturer had enough chances to fix a defect."),
    ("2004", "changed", "Proposition 64",
     "Limits private Unfair Competition Law suits to people who lost money or property."),
    ("2017", "added", "McGill v. Citibank",
     "A contract can't waive the right to seek a public injunction."),
    ("2021", "added", "Consumer Financial Protection Law",
     "Creates the DFPI to police lenders and fintech companies."),
    ("2024", "added", "Honest Pricing Law",
     "Most businesses must include mandatory fees in advertised prices."),
    ("2025", "changed", "AB 1755 and SB 26",
     "New lemon law procedures, made opt-in for manufacturers in April 2025."),
    ("2025", "added", "Medical debt off credit reports",
     "Medical debt can no longer appear on California credit reports."),
    ("2026", "added", "CARS Act",
     "Car dealers must show total prices and offer a 3-day cancellation on many used cars."),
]

POSTS = [
    {
        "slug": "introducing-the-ccpaa", "date": "2026-11-27", "when": "November 2026",
        "topics": ["Association news"],
        "title": "Introducing the California Consumer Protection Attorneys Association",
        "summary": "A new statewide association of consumer attorneys, advocates, and allies, formed to defend the laws that protect California consumers.",
        "body": """
<p>California has some of the strongest consumer protection laws in the country. They exist because people fought for them, and they last only as long as people defend them. The California Consumer Protection Attorneys Association (CCPAA) is being formed to do that work together.</p>
<p>The association was founded by Daniel T. LeBel, a San Francisco consumer protection attorney. It brings together consumer attorneys, community and advocacy groups, and public agencies around four commitments.</p>
<ul>
<li><strong>Educate.</strong> Public education for consumers, and programs that keep attorneys current on California consumer law.</li>
<li><strong>Advocate.</strong> Legislative advocacy and public awareness campaigns to strengthen consumer protections and push back on efforts to weaken them.</li>
<li><strong>Litigate.</strong> Support for legal action that holds businesses accountable, including help with appeals and a planned litigation fund.</li>
<li><strong>Uphold ethics.</strong> High ethical standards for consumer attorneys, so clients' interests always come first.</li>
</ul>
<h2>Why now</h2>
<p>The last two years brought real changes to California consumer law. New lemon law procedures took effect in 2025, a new car-buying law took effect in October 2026, and new rules on hidden fees and medical debt reached consumers in 2024 and 2025. Each change was decided in Sacramento, and each one shows how much depends on who shows up to make the case.</p>
<h2>The first year</h2>
<p>In its first year, the association plans to form its board, build the Consumer Protection Attorney Directory, grow a network of attorneys who can take on consumer cases, hold its first Sacramento Lobby Day, and begin programs for attorneys. Membership and online giving will open as those pieces come together.</p>
<h2>How to get involved</h2>
<p>Attorneys can apply for Founding Membership now, and anyone can ask to join the journal list. Organizations that share the association's goals are invited to get in touch.</p>
""",
    },
]
