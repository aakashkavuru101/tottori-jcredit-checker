# Sources

Downloaded 2026-12-24. Files live under `data/raw/`, which Git ignores.

| File | Source | SHA-256 | Terms |
|---|---|---|---|
| `tottori/r6shinrinbo_tottori.csv` (register as of 2025-04-01) | [森林簿](https://www.geospatial.jp/ckan/dataset/shinrinbo_tottori) | `19c0c37edf1d8f43642e978c4074fe524895439f9ffabba0667af77337f09da1` | Dataset page states PDL 1.0 unless noted, commercial use allowed. Author: 鳥取県 林政企画課 |
| `tottori/r6shinrinkeikakuzu_tottori.zip` (map as of 2025-04-01) | [森林計画図](https://www.geospatial.jp/ckan/dataset/shinrinkeikakuzu_tottori) | `938f736b487772b68dc02b5b282aabbab946b029678387f3355dc9438b49c2a5` | `TODO: verify` on the dataset page |
| `tottori/tree_species_31402.gpkg` (LiDAR species, Hino Town, surveyed 2019) | [樹種ポリゴン](https://www.geospatial.jp/ckan/dataset/tree_species_tottori) | `56f0db85fd3b578b589e5cbdd92f22adb44c14892619fafe6ffb1d4af98149d2` | Prefecture's open data terms |

The J-Credit site returned 403 to command-line downloads on 2026-12-24. It opens in a normal browser.

## J-Credit registry documents

Links were read from the registry page. Each file is at `https://japancredit.go.jp/pdf/jcrd/<file>`. Reuse terms: `TODO: verify`.

| File | Document | SHA-256 |
|---|---|---|
| `00482_65_1.pdf` | No. 482 plan | `085bbe7ac859dce2969c707209f5c4c87801df159cd923efb2af9c38a6f7b0da` |
| `00482_65_2.pdf` | No. 482 validation report | `ea4c37b6723c7341554f8aac8240a251a4dd6f66088a21da9455a4a5b9283072` |
| `00329_1.pdf` | No. 329 plan | `d74a1f888fc7605cadd94ecebbb8b06ed9f88f72d24ceefe87dc188138c6b96e` |
| `00329_2.pdf` | No. 329 validation report | `b80e1e4742568f94126e1ccc42f1c23398d3f8d8784626c30eb74b028dbafb9c` |
| `00230_1.pdf` | No. 230 plan | `eca7b0c0e3ce06ac507c5f27043f11aa7bae0101cbfac3c9b6a47ea37442e51c` |
| `00230_2.pdf` | No. 230 annex | `34ad247c8f83102de5052632990d37bb0d04179e11608067727e9379b671db73` |
| `00230_3.pdf` | No. 230 validation report | `8db4381053f467427c2347d58088295d327465e5adc1a4d1e7b6aa995bea1923` |
| `00230_65_1.pdf` | No. 230 change notice | `aa308a8d18496cb5fdf12d2676981317e38379452a221de488b8ff1b993188c4` |
| `00230_65_2.pdf` | No. 230 re-validation report | `070f69275b07c10dfd0a838ec12f0e07901110d9b8661cf949623c2d48ddd1d9` |
| `00100_1.pdf` | No. 100 plan | `758f50d02cdc92951da8dcdf7df70bdfdc21325e4f2b0f9c118605ffa4e3b78e` |
| `00100_2.pdf` | No. 100 annex, scanned | `b6b6026ba717937d7eb960c815e78599305c58964303f97edcf6b1841ebd9c4c` |
| `00100_3.pdf` | No. 100 validation report | `e42749988c73d8a21cfd6cbb025e1ed35955fac05b021614e87320deb0e959e9` |
| `00100_4.pdf` | No. 100 change notice | `10a1f023ebcb5d96c0361ff42938d9bf66d2798dc1fd228ad82cdc8a41fc8d9c` |

## Rules

Older versions are linked from the site's [methodology](https://japancredit.go.jp/about/methodology/old.html) and [rulebook](https://japancredit.go.jp/about/rule/old.html) archives.

| File | SHA-256 |
|---|---|
| `rules/FO-001_v5.1.pdf` | `56ba5cd3fa3c57b5ae34e49629ba00f4c21fbbbc67f3aad7f9da936facb04a74` |
| `rules/FO-001_v3.2.pdf` | `f07b5cedb76815a42ca20f8a004b877ba2b4a97f63b6d9f96ff319bacc67dbc0` |
| `rules/FO-001_v2.4.pdf` | `258339f0afefee5a0ce56f6235995ff348aa40281cccf66a92a8b07dc6af9443` |
| `rules/FO-001_v2.1.pdf` | `5bcf9fcded41c2a67248cf2deeea443044798503b59a380a448464188064bf53` |
| `rules/05_monitoring_shinrin_v3.10.pdf` | `14ba5ef4c4a1c70aa29e35c144bb29b228f8c8a7cd7bf2aa2208f13dea91462d` |

`data/plans/00100_monitoring_areas.json` was transcribed from `00100_2.pdf`, pages 5 and 6.
