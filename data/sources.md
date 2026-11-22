# Source registry

Every source is checked here before any text from it enters the dataset. A
transcription or scholarly edition can carry its own terms even when the underlying
text is public domain, so record both.

Decision is one of: use, drop, undecided.

**State on 2026-11-22: checked and downloaded.** Every source marked "use" was fetched
by `src/download.py`: the first eight on 2026-11-14, the Whitman Archive 1891-92 file
on 2026-11-21, the Whitman Archive 1855 file and seven Wikiquote pages on 2026-11-22.
File names, sizes, checksums and retrieval dates are in `data/raw_manifest.json`. Edition statements marked **[file]** were then read in
the downloaded file itself.

How each fact was checked is marked: **[page]** read on the site (2026-11-14 unless
another date is given),
**[agent]** reported by a research subagent that read the page, **[file]** read in the
downloaded raw file, **[owner]** page text the owner pasted on 2026-11-21 (for sites
that block scripts), **[repo]** read in a file on GitHub on 2026-11-21, **[general]**
general knowledge not confirmed from a page.

## Site terms

### Project Gutenberg (gutenberg.org)

Pages read 2026-11-14 [agent]: `policy/robot_access.html`, `policy/terms_of_use.html`,
`policy/license.html`, `policy/permission.html`, `MIRRORS.ALL`, `help/mirroring.html`.

- **Automated access.** The main site is "intended for human users only"; automated
  use leads to an IP block. Scripts are pointed to the mirrors in `MIRRORS.ALL` or to
  the `robot/harvest` endpoint (example uses `wget -w 2`). The terms also ask users
  not to deep-link to files.
- **Reuse.** For texts that are public domain in the USA, licence section 1.C allows
  nearly any use "as long as all references to Project Gutenberg are removed".
  `permission.html`: "No permission is needed for non-commercial use", and citing
  Project Gutenberg is optional. Royalties apply only to commercial use of the
  trademarked name.
- **Outside the USA.** Gutenberg makes no claim about copyright status elsewhere and
  tells non-US users to check local law.
- **Datasets and machine learning.** Not mentioned on any of the four policy pages.

How this project complies: fetch from the mirror `https://gutenberg.pglaf.org/`
(listed in `MIRRORS.ALL` as Project Gutenberg's own high-speed mirror), one request at
a time with a 2-second pause; strip the Gutenberg header and licence footer before any
text enters the dataset; keep raw files out of git; credit the ebook number here.

### English Wikisource (en.wikisource.org)

Pages read 2026-11-14 [agent]: `Wikisource:Copyright_policy`, Wikimedia Terms of Use
(only the first half came through verbatim; section 7 on licensing was read as a
summary), User-Agent policy, `API:Etiquette`.

- **Reuse.** Wikisource hosts works that are public domain or compatibly licensed.
  Each work page used here carries a PD-old tag (author died 100 or more years ago).
  The site footer says "Text is available under the Creative Commons
  Attribution-ShareAlike License; additional terms may apply." No page read says in
  so many words that a public-domain text stays public domain once transcribed.
- **Automated access.** Scripts should send an informative User-Agent with contact
  information or may be blocked; generic agents get HTTP 403. Requests should be made
  in series, with `maxlag` for non-interactive jobs.

How this project complies: every passage from Wikisource is credited to its page and
scan. If the share-alike notice is read as covering the transcription, those passages
are redistributed under CC BY-SA 4.0 and nothing stricter; if it is not, they are
public domain. Either reading permits the use. Requests go through the MediaWiki API,
in series, with a descriptive User-Agent. The User-Agent carries no personal contact
unless the owner sets one.

### Whitman Archive (whitmanarchive.org): cleared on 2026-11-21

The site puts a bot check in front of scripts, so on 2026-11-14 its terms could not be
read and the check was not worked around. On 2026-11-21 the owner opened the
Conditions of Use page (`whitmanarchive.org/about/conditions-of-use`) and pasted its
text.

- **Site policy [owner].** "The policy of the Whitman Archive is to make as many of
  the resources as possible available under a Creative Commons Attribution 4.0
  International (CC BY 4.0) license. Users should consult each item to determine the
  rights governing use." Images of manuscripts need the holding institution's
  permission. Linking needs no permission.
- **Required credit for CC BY 4.0 content [owner].** The complete title of the
  Archive (The Walt Whitman Archive), the names of the general editors, the names of
  contributors to the digital file, the title of the page or document, and the URL.
- **Item rights [repo].** Each edition file in the Archive's data repository
  (`github.com/whitmanarchive/whitman-leaves_of_grass`, branch `dev`) states in its TEI
  header: "The text of the original item is in the public domain. The text encoding
  was created and/or prepared by the Walt Whitman Archive and is licensed under a
  Creative Commons Attribution 4.0 International License (CC BY 4.0). Any reuse of this
  material should credit the Walt Whitman Archive." Page images are excluded:
  permission to reproduce them was granted "for this publication only". Checked for
  all seven edition files, 1855 to 1891-92. The repository itself has no licence file;
  the rights are stated per file, as the Conditions of Use say.
- **Access.** GitHub is not behind the bot check, so a download script can fetch a file
  pinned to a commit and verify its checksum.

How this project complies: text only, never page images; each passage from the Archive
carries the credit below; files are fetched from GitHub by commit, one request at a
time.

Credit line for the 1891-92 file: *Leaves of Grass (1891–1892)*, The Walt Whitman
Archive, gen. ed. Matt Cohen, Ed Folsom, and Kenneth M. Price; transcription and
encoding by Elizabeth Lorang, Brett Barney, Lisa Renfro, Whitney Helms, Stacey Berry,
Melody S. Han, Zach Bajaber, Kelly Tetterton, Nicole Gray, Ed Folsom, Kenneth M. Price,
Said Fallaha and Kevin McMullen; https://whitmanarchive.org/item/ppp.00707; CC BY 4.0.

Credit line for the 1855 file: *Leaves of Grass (1855)*, The Walt Whitman Archive, gen.
ed. Matt Cohen, Ed Folsom, and Kenneth M. Price; transcription and encoding by Elizabeth
Lorang, Brett Barney, Zach Bajaber, Kelly Tetterton, Ed Folsom, Kenneth M. Price and
Nicole Gray; https://whitmanarchive.org/item/ppp.00271; CC BY 4.0. Names read in the
file's TEI header on 2026-11-22.
The general editors are those named on the Conditions of Use page; the file's own
header names Ed Folsom and Kenneth M. Price.

### English Wikiquote (en.wikiquote.org): cleared for matching only, 2026-11-22

Used only by the fame rule (spec section 2.3): passages are compared with the
quotations on seven pages. No Wikiquote text enters the dataset.

- **Terms [page, 2026-11-22].** `Wikiquote:Copyrights` (a policy draft) says that
  material produced by Wikiquote's editors, "including the selection and arrangement of
  quotes", is licensed under CC BY-SA and the GFDL, with the Wikimedia Terms of Use as
  additional terms. Quotations keep the status of their source: these are all from
  public-domain works.
- **Automated access.** Same as Wikisource: the MediaWiki API, in series, with
  `maxlag`.

How this project complies: the pages are fetched once, at fixed revisions (`oldid`),
kept out of git like other raw files, and used only to compute eight-word overlaps.

### Frankenstein Variorum (frankensteinvariorum.org): not used as a source

Checked on 2026-11-22 by a research subagent that read the pages [agent].

- **Licences conflict.**
  - The website footer: CC BY-NC 4.0.
  - The data repository `github.com/FrankensteinVariorum/fv-data`: the Unlicense
    (public domain dedication).
  - The TEI files inside it: CC BY-SA 3.0 Unported.
  - A deposit of the collations on KiltHub (CMU, DOI 10.1184/R1/11538798): CC BY 4.0.
- **Editions.** Its 1818 and 1831 texts were converted from the 1990s Pennsylvania
  Electronic Edition and corrected against "print and facsimile editions". No copy is
  named, so under this project's rules its edition is not stated.
- **Form.** 33 collation chunks with word-span alignment between five witnesses (the
  manuscript, 1818, the Thomas copy, 1823, 1831), in TEI files pinned by commit.
- **No terms found** on automated access or use in datasets.

Decision: Shelley's passages keep coming from the Gutenberg files. The Variorum may
be used to check our alignment or our transcriptions if only agreement figures are
published, and it is cited when used.

Used on 2026-11-22 as a second transcription (owner's decision). The 57 chapter files
for 1818 and 1831 were fetched from `fv-data`, pinned to commit `2debfb7`
(`2023-variorum-chapters/`), and compared paragraph by paragraph with Gutenberg #41445
and #42324 by `src/transcheck.py`:

| Text | Paragraphs compared | Word disagreements |
|---|---|---|
| 1818 | 766 of 808 | 28 |
| 1831 | 782 of 803 | 18 |

Inside the sampled passages there were 8, and they could not be settled without a
scan, so they are listed as unresolved in `data/transcription_slips.tsv`. Only our own
words and the counts are written to the committed report; no Variorum reading is. The
many "form" differences are mostly words that run together where the Variorum's
collation segments meet without a space.

Citation: *Frankenstein Variorum*, Beshero-Bondar et al., https://frankensteinvariorum.org;
data from `github.com/FrankensteinVariorum/fv-data`; collations deposited as DOI
10.1184/R1/11538798 [agent]. The full list of editors should be confirmed on the site's
people page before the methods note cites it.

### Internet Archive (archive.org): cleared for checking, 2026-11-22

The terms page returned no text to a script, because it needs JavaScript. On
2026-11-22 it was read in a browser [page]. The Terms of Use are dated 31 Dec 2014:

- access is "granted for scholarship and research purposes only";
- use is limited to "noninfringing or fair use under copyright law";
- a licence declared on an item may be followed;
- a request asks that publications based on the Collections list the Archive in
  their bibliography.

Nothing is said about scripts. One file was fetched, once, by `src/download.py`.

Items found:

- Wordsworth's 1805 *Prelude* as raw OCR (see below).
- Henry James, *The American*, Boston: James R. Osgood, 1877, the first edition
  (`archive.org/details/jamesamerican`). A community upload of a Google Books scan,
  marked Public Domain Mark 1.0 on the item page [agent]. The OCR has about four
  errors per thirty lines and keeps running heads and line-end hyphens [agent].
- Later printings of *The American* (Houghton, Mifflin from the 1877 plates; Macmillan
  1879; Tauchnitz 1878) and the Atlantic Monthly volumes 37 to 39 with the serial
  [agent].

The 1877 Osgood scan's OCR (`jamesamerican_djvu.txt`, 803,957 bytes, source
`ia_american1877`) is used to check Gutenberg #177, with the owner's approval. Its MD5
matches the Archive's published value. The OCR's title page reads Boston, James R.
Osgood and Company, 1877. No text from it enters the dataset. The other items are not
used.

### Representative Poetry Online (rpo.library.utoronto.ca): not cleared

Its 1805 *Prelude* pages say the selections are "reprinted here by the permission of
The Clarendon Press, Oxford", and the site claims copyright in everything except the
poetry [agent]. No terms-of-use page was found. Dropped.

## Sources

Gutenberg file names and byte sizes come from the mirror's directory listings, read
2026-11-14 [page]. All Gutenberg catalogue pages say "Public domain in the USA" [agent].

| Author and work | Version and edition | URL | Copyright status | Site terms | Decision | Notes |
|---|---|---|---|---|---|---|
| Shelley, *Frankenstein* | 1818. Transcriber's note: produced "from a photo-reprint of the 1818 edition"; title page London, Lackington, Hughes, Harding, Mavor, & Jones, 1818 [file] | Gutenberg #41445, `gutenberg.pglaf.org/4/1/4/4/41445/41445-0.txt`, 410,868 bytes | Author d. 1851 [general]; PD in USA per Gutenberg; PD under life+100 | Gutenberg | **use** | |
| Shelley, *Frankenstein* | 1831. Transcriber's note: produced "from a photo-reprint of the 1831 edition"; title page London, Colburn and Bentley, 1831 [file] | Gutenberg #42324, `gutenberg.pglaf.org/4/2/3/2/42324/42324-0.txt`, 438,367 bytes | As above | Gutenberg | **use** | |
| Shelley, *Frankenstein* | Unstated | Gutenberg #84 | PD in USA | Gutenberg | drop | Catalogue names no edition and points to #41445 and #42324 as "improved editions" [agent] |
| Coleridge, "Ancient Mariner" | 1798. Title page: *Lyrical Ballads*, London, J. & A. Arch, 1798 [file] | Gutenberg #9622, `gutenberg.pglaf.org/9/6/2/9622/9622-0.txt`, 153,266 bytes | Author d. 1834 [general]; PD in USA; PD under life+100 | Gutenberg | **use** | Archaic spelling is a surface cue |
| Coleridge, "Ancient Mariner" | 1834 text, as printed in *Complete Poetical Works*, ed. E. H. Coleridge, Oxford, Clarendon Press, 1912, vol. 1. Preface: the text "follows that of the last edition ... published in the author's lifetime", Pickering 1834 [page] | Gutenberg #29091, `gutenberg.pglaf.org/2/9/0/9/29091/29091-0.txt`, 1,208,449 bytes | Poem PD as above. Editor d. 1920 [general]; 1912 publication, PD in USA. Only the poem text is used, not the editor's notes | Gutenberg | **use** | The editor's line numbers, footnote marks and notes are stripped by code. So is the marginal gloss, which is Coleridge's own but has no counterpart in 1798 |
| Coleridge, "Ancient Mariner" | Unstated | Gutenberg #151 | PD in USA | Gutenberg | drop | Neither catalogue nor file front matter names a printed edition [agent] |
| Coleridge, "Ancient Mariner" | 1798, *Lyrical Ballads*, London, J. & A. Arch. Scan-backed from `Index:Lyrical Ballads (Coleridge).djvu`; all 49 pages validated [agent] | `en.wikisource.org/wiki/Lyrical_Ballads_(1798)/The_Rime_of_the_Ancyent_Marinere` | Page tagged PD-old [agent] | Wikisource | second transcription | Used on 2026-11-22 to check Gutenberg #9622. They disagree in 3 words of the whole poem. The 1798 scan confirms #9622 at two ("wither'd", "dawn'd"), so the validated Wikisource text is wrong there. At the third, #9622 has the reading of the 1798 printed errata ("these") and Wikisource the reading printed on the page ("those"), with a footnote. No second transcription of the 1834 text was found on Wikisource or Gutenberg [agent] |
| Whitman, *Leaves of Grass* | 1855, Brooklyn. Scan-backed transcription from `Index:Leaves of Grass (1855).djvu`; index status "Proofread", not all pages validated; 12 poems as sub-pages [agent] | `en.wikisource.org/wiki/Leaves_of_Grass_(1855)` | Author d. 1892 [general]; page tagged PD-old | Wikisource | second transcription | Whitman's early text in milestone 1 (the pilot still uses it). Since 2026-11-22 it is the second transcription against which the Archive's 1855 text is checked. Compared word by word, the two disagree in 35 words of about 30,000; nearly all are OCR slips on the Wikisource side ("cast" for east, "car" for ear, "1s" for is) |
| Whitman, *Leaves of Grass* | 1855, Brooklyn. TEI header: University of Iowa copy, FOLIO PS3201 1855, copy 1 [file] | Whitman Archive `ppp.00271`; `github.com/whitmanarchive/whitman-leaves_of_grass`, `source/tei/ppp.00271.xml`, 339,399 bytes; last changed in commit `6a742f2` (2025-01-22) | Original PD; encoding CC BY 4.0, credit the Archive [file] | Whitman Archive | **use** | Whitman's early text since 2026-11-22. Fetched pinned to commit `6a742f2`. Two slips ("aman", "audand") and two unresolved readings are listed in `data/transcription_slips.tsv`. The scan Wikisource used reads "And the night is for you" on page 49 where this file has "And the day and night are for you"; the copies may differ, as copies of 1855 do. The TEI header carries an editor's comment asking to confirm the copy and issue |
| Whitman, *Leaves of Grass* | 1891-92, Philadelphia, David McKay. TEI header: University of Virginia copy, PS3201 1892, copy 1 [repo] | Whitman Archive `ppp.00707`; `github.com/whitmanarchive/whitman-leaves_of_grass`, `source/tei/ppp.00707.xml`, 1,565,497 bytes; last changed in commit `3d67c67` (2022-12-07) | Original PD; encoding CC BY 4.0, credit the Archive [repo] | Whitman Archive | **use** | States its edition. Whitman's late text since 2026-11-21, replacing Gutenberg #1322. Fetched from GitHub pinned to commit `3d67c67`; read by `parse_tei_whitman` in `src/texts.py`. Each passage records its XML lines and its page images. Two words broken at a line end without markup ("entrench- ments", "sharp- eyed") and one poem opening typed in capitals ("LO, the moon ascending") were seen; none is in a pair |
| Whitman, *Leaves of Grass* | Late text, edition unstated | Gutenberg #1322, `gutenberg.pglaf.org/1/3/2/1322/1322-0.txt`, 760,829 bytes | PD in USA | Gutenberg | second transcription | Replaced by Whitman Archive `ppp.00707` on 2026-11-21; kept as the second transcription against which `ppp.00707` is checked. In the twelve poems used, nearly all disagreements are errors in #1322 ("hosing" for hoeing, "malls" for mails), and #1322 has two lines ("Thruster holding me tight") that the Archive's 1891-92 text does not, so it is not a clean 1891-92 text. In all five pilot passages its text matched the Archive's word for word after normalization. Catalogue and front matter name no edition [agent]. The file's last book is "Good-Bye my Fancy" (Book XXXV) [file]. That annex joined *Leaves of Grass* in the 1891-92 edition [general], so the text follows that arrangement or a later reprint of it. Which printing is not established. The file also joins two verse lines in at least one place |
| Whitman, *Leaves of Grass* | 1882, Philadelphia, Rees Welsh (1881 text) | `en.wikisource.org/wiki/Leaves_of_Grass_(1882)` | Page tagged PD-old | Wikisource | drop | Marked "not proofread" [agent] |
| Whitman, *Leaves of Grass* | Unstated | Gutenberg #23979 | PD in USA | Gutenberg | drop | No edition statement [agent] |
| James, *The American* | Early text, edition unstated; file carries the date 1877 [agent] | Gutenberg #177, `gutenberg.pglaf.org/1/7/177/177-0.txt`, 794,196 bytes | Author d. 1916 [general]; PD in USA; PD under life+100 | Gutenberg | **use**, with a caveat | No transcriber's note. The title area reads "1877" [file]. The text differs from the New York Edition throughout and has American spelling, so it is an earlier text, but which printing (1877, 1879 or 1883 [general]) is not established. The bounded search of 2026-11-22 found no replacement: Wikisource has no transcription of an early edition, and the Internet Archive's 1877 scan is raw OCR on a site whose terms could not be read (see above). A note on Wikisource's versions page says an untraced Gutenberg text matches the first American edition [agent]; it cites nothing. **Compared with the OCR of the 1877 Osgood first edition on 2026-11-22**, at the 75 sampled passages plus three dropped ones (`src/editioncheck.py`), #177 is not that edition. It has two readings that 1877 lacks and the New York Edition has ("His scant ill-made coat" for "little", "even though" for "though"), so it probably follows a revised printing (1879 or 1883), which cannot be named without those scans. It also has two slips where 1877 and 1907 agree against it ("and begun", "was not shot") and one unresolved reading ("conversations"); all three are in `data/transcription_slips.tsv` |
| James, *The American* | New York Edition, vol. II, New York, Charles Scribner's Sons, 1907. Scan-backed; index "Done", all pages validated; 26 chapter sub-pages [agent] | `en.wikisource.org/wiki/The_American_(New_York:_Charles_Scribner's_Sons,_1907)` | Page tagged PD-old | Wikisource | **use** | 26 chapter sub-pages, listed in the manifest. Each passage records its scan pages. Validated, yet 18 slips were found ("Pare Monceau", "hap pened", "Don't you're member", dashes typed as hyphens); they are listed in `data/transcription_slips.tsv` and passages containing them are left out. Eight passages read against the scans on 2026-11-22 matched word for word |
| James, *Roderick Hudson* | New York Edition, vol. I, 1907. Scan-backed, validated [agent] | `en.wikisource.org/wiki/Roderick_Hudson_(New_York:_Charles_Scribner's_Sons,_1907)` | Page tagged PD-old | Wikisource | drop | Clears, but the only early text (Gutenberg #176) states no edition and may be the 1879 revision. Held in reserve |
| James, *Daisy Miller* | 1879, first American book appearance, stated in the file [agent] | Gutenberg #208; also scan-backed on Wikisource | PD in USA | Gutenberg | drop | Clears, but no New York Edition transcription was found to pair it with |
| James, other tales and *The Portrait of a Lady* | New York Edition | Wikisource | | | drop | The relevant New York Edition volumes are not transcribed [agent] |
| Wordsworth, *The Prelude* | 1805 text, ed. E. de Selincourt, Oxford, 1926 (scan is the 1950 impression) | `archive.org/details/bwb_Y0-DHC-132` | First published 1926; editor d. 1943 [agent]. No rights statement on the item | Not cleared | drop | Raw OCR with the 1805 text, the 1850 text and the apparatus as separate blocks on each page; needs cleaning that cannot be checked cheaply |
| Wordsworth, *The Prelude* | 1805 text, Digital Library of India scan dated 1928 | `archive.org/details/in.ernet.dli.2015.227237` | Item says "In Public Domain"; date disputed by users [agent] | Not cleared | drop | Raw OCR, not read |
| Wordsworth, *The Prelude* | 1805 text, from de Selincourt 1933 | Representative Poetry Online | Reprinted by permission | Not cleared | drop | See site terms above |
| Wordsworth, *The Prelude* | 1850 text, in *Poetical Works*, ed. W. Knight, 1896, vol. 3 [page] | Gutenberg #12383 | Author d. 1850; PD in USA | Gutenberg | drop | The source clears, but there is no cleared 1805 text to pair it with. Not downloaded |

## Downloaded

| Source id | Files | Site | Size |
|---|---|---|---|
| `pg41445` | `41445-0.txt` | gutenberg.pglaf.org | 410,868 bytes |
| `pg42324` | `42324-0.txt` | gutenberg.pglaf.org | 438,367 bytes |
| `pg9622` | `9622-0.txt` | gutenberg.pglaf.org | 153,266 bytes |
| `pg29091` | `29091-0.txt` | gutenberg.pglaf.org | 1,208,449 bytes |
| `pg1322` | `1322-0.txt` | gutenberg.pglaf.org | 760,829 bytes |
| `pg177` | `177-0.txt` | gutenberg.pglaf.org | 794,196 bytes |
| `wa_lg1891` | `ppp.00707.xml`, fetched 2026-11-21 | raw.githubusercontent.com, commit `3d67c67` | 1,565,497 bytes |
| `wa_lg1855` | `ppp.00271.xml`, fetched 2026-11-22 | raw.githubusercontent.com, commit `6a742f2` | 339,399 bytes |
| `wq_fame` | 7 rendered Wikiquote pages at fixed revisions, fetched 2026-11-22 | en.wikiquote.org API | 0.7 MB together |
| `ia_american1877` | `jamesamerican_djvu.txt`, fetched 2026-11-22, check only | archive.org | 803,957 bytes |
| `fv_chapters` | 57 Frankenstein Variorum chapter files (1818, 1831), fetched 2026-11-22, check only | raw.githubusercontent.com, commit `2debfb7` | 2.7 MB together |
| `ws_rime1798` | 1 rendered Wikisource page, fetched 2026-11-22, check only | en.wikisource.org API | 94,502 bytes |
| `ws_log1855` | 12 rendered poem pages | en.wikisource.org API | 0.6 MB together |
| `ws_american1907` | 26 rendered chapter pages | en.wikisource.org API | 1.2 MB together |

`python3 -I src/download.py` recreates `data/raw/` and checks every file against the
manifest. Wikisource pages can be edited after the retrieval date; if one has changed,
the script reports a checksum mismatch.
