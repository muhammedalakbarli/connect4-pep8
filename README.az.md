# Connect 4: PEP 8 refaktoru

[English](README.md) · **Azərbaycanca**

Terminalda iki nəfərlik Connect 4 oyunu, iki versiyada: orijinal kod və PEP 8-ə
uyğun refaktor olunmuş kod. İkisi də eyni cür oynanır, fərq kodun necə
oxunmasındadır.

Repo-da üçüncü versiya da var: qrafikası, səsi və kompüter rəqibi olan masaüstü
oyun.

| Versiya | Nədir | Kod |
|---|---|---|
| 0.1 | Orijinal terminal oyunu | [`connect4_original.py`](connect4_original.py) |
| 0.2 | Eyni oyun, PEP 8-ə uyğun refaktor olunub | [`connect4.py`](connect4.py) |
| 1.0 | Masaüstü oyun | [`connectfour/`](connectfour/) |

## Terminal oyunu

Python 3.9 və ya daha yeni versiya kifayətdir, heç nə quraşdırmaq lazım deyil.

```bash
git clone https://github.com/muhammedalakbarli/connect4-pep8.git
cd connect4-pep8
python connect4.py
```

Orijinal versiya üçün: `python connect4_original.py`.

Linter (flake8) orijinalda 13 xəta tapır, refaktor olunmuş kodda isə 0. Nəyin
niyə dəyişdiyi [`REFLECTION.md`](REFLECTION.md)-dədir.

## Masaüstü oyun

![Kompüterə qarşı oyun, diaqonal qələbə ilə bitir](docs/gameplay.gif)

Python 3.10 və ya daha yeni versiya lazımdır. Klonladığınız qovluqda:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
connectfour
```

Linux-da `./play.sh` bunu bir addımda edir, `./packaging/install-desktop.sh`
isə oyunu proqramlar menyusuna əlavə edir.

| Düymə | Nə edir |
|---|---|
| Siçan və ya `1`–`7` | Sütuna daş atır |
| `←` `→`, sonra `Enter` | Sütun seçib atır |
| `U` və ya `Ctrl+Z` | Geri al (kompüterə qarşı: onun cavabı və sizin gedişiniz) |
| `H` | İpucu: mühərrik yaxşı gedişi göstərir |
| `Esc` | Fasilə |
| `M` | Səsi açır və ya bağlayır |
| `F11` / `F12` | Tam ekran / ekran şəkli (`~/Pictures`) |

- **Mühərrik:** bitboard, alfa-beta budamalı negamax və keçid cədvəli.
  Düşünərkən daşı hesabladığı sütunun üstündə saxlayır, məcburi qələbə tapanda
  neçə gediş qaldığını deyir.
- **Səviyyələr:** Asan (2 gediş dərinlik), Orta (4), Çətin (9) və Usta
  (1.6 saniyə dərinləşən axtarış, açılışda 11–12 gediş).
- **Qrafika:** lövhə və daşlar proqram açılanda numpy ilə çəkilir. Daş lövhənin
  arxasından düşür və sıçrayır.
- **Səs:** real yazılmış səslər. Daş düşdüyü tərəfdən eşidilir, hündürdən
  düşəndə daha gur səslənir.

Testlər, layihənin quruluşu və lisenziyalar haqqında ətraflı məlumat
[ingiliscə README](README.md)-dədir.

Connect Four Hasbro şirkətinin ticarət nişanıdır. Bu, qeyri-kommersiya tələbə
layihəsidir və Hasbro ilə əlaqəsi yoxdur.
