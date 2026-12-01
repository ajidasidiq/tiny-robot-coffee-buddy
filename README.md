# Tiny Robot Coffee Buddy

![Tiny Robot Coffee Buddy](entry.png)

A cozy little robot buddy holding a warm cup of coffee, drawn entirely in
code — one square picture (768×768 PNG) for the make.fun
**Tiny Robot Coffee Buddy Art Jam** bounty.

## What it draws

A tiny cream-and-teal robot with big bright eyes, blushing cheeks and a
delighted smile, holding a steaming cup of coffee with both hands. Warm
cream background, soft sun glow, floating hearts and sparkles, and a wooden
table below — a complete cozy picture that reads clearly even as a small
game icon.

## How it works

`main.py` uses only the Python standard library — no Pillow, no numpy, no
external packages. It rasterizes the picture with a small software renderer
(rounded rectangles, discs, ellipses, capsules and polygons, all
anti-aliased) and encodes the PNG by hand with `zlib` + `struct`.

The output is fully deterministic: fixed geometry, no randomness, no
timestamps — every run produces a byte-identical PNG.

## Run it

```sh
python3 main.py
```

Writes the picture to `/output/entry.png` (or `$OUT` if set). 768×768,
well under the 1 MiB limit.

## License

MIT — see [LICENSE](LICENSE).
