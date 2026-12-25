# Supermarket Expiry Scanner

This phone app spots out-of-date food from one photo of a shelf.

<p align="center"><img src="readme/how_it_works.gif" width="300" alt="The app on a phone. It scans a shelf of six packs, puts a box round each one, and lists two packs to take off and two to check by hand. Each one is dealt with, and the shelf is done."></p>

- **Red:** the date has passed. Take it off the shelf.
- **Green:** the date is fine. Leave it.
- **Orange:** the app can't see the date, or isn't sure of it. Check it by hand.

**Try it yourself** on three shelves: open [page/index.html](page/index.html), press the download button at the top right, then double-click the file you downloaded. It is a working model: the scans were done earlier on my Mac and saved in the page.

## The problem

Someone in the shop has to check the date on every pack by hand.

Asda was fined £1.93 million across five cases for food past its use-by date. It has since changed how it checks dates.

The five cases: [Derby](https://localgovernmentlawyer.co.uk/58891-supermarket-giant-handed-250k-fine-following-trading-standards-investigation-by-council-into-food-beyond-use-by-date), [Cornwall](https://www.cornwall.gov.uk/council-news/communities-and-housing/asda-fined-410-000-for-selling-out-of-date-food-at-stores-in-cornwall), [Cardiff](https://www.itv.com/news/wales/2025-07-16/asda-fined-for-selling-out-of-date-food-in-cardiff), [Knowsley](https://www.foodmanufacture.co.uk/Article/2025/10/02/asda-fined-130k-for-selling-food-past-use-by-date) and [Barnsley](https://www.barnsley.gov.uk/news/local-supermarket-ordered-to-pay-500-000-fine-for-food-safety-offences).

## Does it work?

The worst mistake is a green box on food that is out of date, so I count that first.

I locked away half of the photos at the start. For the final test I made 20 shelves from them, with 120 packs. The app scanned each shelf once.

| Packs | Red | Green | Orange | No box |
| --- | --- | --- | --- | --- |
| Really out of date (40) | 33 | **0** | 7 | 0 |
| Really fine (60) | 0 | 48 | 12 | 0 |
| Date covered up (20) | 0 | 0 | 20 | 0 |

**None of the 40 out-of-date packs got a green box.**

Before the test I set a score: no out-of-date pack shown green, and at least 9 in 10 packs the right colour. The app passed the first half and missed the second. 101 of 120 packs got the right colour, and I wanted 108. The other 19 all came out orange, so staff would check them by hand.

40 is a small number. In a bigger test, up to 8 in 100 out-of-date packs could still get past it.

**Does it save time?** I timed myself on shelves I hadn't seen before. By eye, a shelf of six packs took me about 32 seconds. With the boxes on, it took about 14, and I found every out-of-date pack both ways. That was on a screen, with 4 shelves by eye and 5 with the boxes. I left out one more, because I stopped in the middle of it.

The scan isn't in that time. It takes about 43 seconds a shelf on my laptop, so today the app only saves time if staff can do something else while it scans.

## How it works

1. Florence-2 finds every pack in the photo, and the app puts a box round it. It looks at each box again, up close, to be sure there is only one pack in it.
2. Azure reads all the print in the same photo, and says how sure it is of each word.
3. The app looks for a date among the words in each box. It trusts a date only if Azure is at least 80% sure of every part of it.
4. It compares the date with today, and picks the colour. If it found no date, or isn't sure of it, the pack is orange.

If the photo was taken from too far away, it asks you to move closer. Milk prints its date smaller than most food, so for a milk shelf it asks for a photo from closer still.

## What it can't do

- It can't read a date the camera can't see, such as one on the lid or the back.
- It sees only the front pack in each row.
- It needs a closer photo than a person does. In one photo of a real shop fridge you can read 19 milk dates, and the app read none of them.
- It can miss a whole pack, above all in a pile or behind a glass door. If a pack has no box, check it by hand.
- It can miss a faint or dotted date, or misread one.
- If another pack or a price card hides part of the date, it asks you to check.
- A shaky, blurred or dark photo leaves more packs to check by hand.
- A strong light can hide exactly the day in a date. Then the app sees only a month, and old food can look fine until that month ends. In my practice photos with lamp light, this could happen to 2 of 22 packs.
- If a date can be read two ways, it asks you to check. For example, 24/10/21 could be 24 October 2021 or 21 October 2024.
- It treats every date as a use-by date.
- It needs the internet, because Azure reads the dates in the cloud.
- The practice shelves are made up. The packs are real, but I cut them out of photos and stood them on a drawn shelf. The next step is a close-up test in a real shop.

## Built with

| Tool | What it does here |
| --- | --- |
| Florence-2 | Finds the packs, on my own Mac |
| Azure Document Intelligence | Reads the dates, in the cloud |
| Power Automate, Excel and Teams | Find missed shelf checks in a list, and send the manager a message for each |
| Python | Runs the tool, the tests and the marking |
| Claude Code | Wrote the code with me |

The code is in [scanner](scanner). The tests and the marking are in [tests](tests) and [marking](marking).

## Credits

The packs come from photos by Seker and Ahn at KIST, used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I cut them out and stood them on a drawn shelf. Their paper is [A generalized framework for recognition of expiration dates on product packages](https://felizang.github.io/expdate/).

Similar tools exist.
