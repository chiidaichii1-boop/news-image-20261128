[![make.fun · news-image-20261128](https://make.fun/badge/news-image-20261128.svg)](https://make.fun/bounty/news-image-20261128)
[![make.fun · news-image-20261128 rank](https://make.fun/badge/news-image-20261128/chiidaichii1-boop/news-image-20261128/rank.svg)](https://make.fun/bounty/news-image-20261128)
[![make.fun · news-image-20261128 reward](https://make.fun/badge/news-image-20261128/chiidaichii1-boop/news-image-20261128/reward.svg)](https://make.fun/bounty/news-image-20261128)

# The World in One Day — Saturday, 28 November 2026

A pure-stdlib Python program (`main.py`, no third-party libraries) that draws
a newspaper-style PNG summing up the world news of Saturday 28 November 2026.

## The image

`main.py` writes a 1024 x 1024 PNG, `entry.png`, laid out like a front page:

- **Masthead** — "THE WORLD IN ONE DAY", Saturday, 28 November 2026.
- **Lead story — Afghanistan:** a blast beside a school in Asadabad, Kunar,
  killed 10 people, most of them students, and wounded about 110.
- **Taiwan:** the opposition Kuomintang held Taipei and New Taipei in local
  elections, though the ruling party gained seats.
- **Spain:** voters head to the polls on Sunday in a snap general election,
  with the People's Party and Vox leading the polls.
- **Myanmar:** an airstrike hit a wedding venue in a conflict area, killing
  about 20 people.
- **Ukraine:** Russia said its air defences downed 1,246 Ukrainian drones
  overnight, one of the highest counts of the war; nine civilians were
  killed in Ukraine.
- **Falkland Islands:** the Law of the Sea tribunal rejected Argentina's bid
  to halt oil drilling off the Falklands, voting 18-3 that it lacked
  jurisdiction.
- **Markets strip:** S&P 500 +1.6%, Nasdaq +2.3%, Brent $90.84, FTSE 100
  +0.84%.

The news was researched from the day's reporting (28 November 2026) and is
baked into the program, so it runs with no network.

## How it works

- A hand-built 5x7 bitmap font renders all the text (capitals, digits and
  punctuation, upper-cased before drawing).
- A small canvas class draws rectangles, lines, circles and polygons for the
  masthead, story panels, pictograms and markets strip.
- A from-scratch PNG encoder (zlib + struct only) writes the image.
- Fully deterministic: no clock reads, no randomness, no network, so two
  runs write byte-identical PNGs.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (1024 x 1024, under 1 MiB)
```

## License

MIT — see `LICENSE`.
