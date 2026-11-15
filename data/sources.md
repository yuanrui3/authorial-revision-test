# Source registry

Every source is checked here before any text from it enters the dataset. A
transcription or scholarly edition can carry its own terms even when the underlying
text is public domain, so record both.

Decision is one of: use, drop, undecided.

**State on 2026-11-14: checked and downloaded.** Every source marked "use" was fetched
on 2026-11-14 by `src/download.py`. File names, sizes, checksums and retrieval dates
are in `data/raw_manifest.json`. Edition statements marked **[file]** were then read in
the downloaded file itself.

How each fact was checked is marked: **[page]** read on the site on 2026-11-14,
**[agent]** reported by a research subagent that read the page, **[file]** read in the
downloaded raw file, **[general]** general knowledge not confirmed from a page.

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

### Whitman Archive (whitmanarchive.org): not cleared

Every request on 2026-11-14, from a fetch tool and from a normal browser, met a
bot-verification wall (HTTP 403). The licence page could not be read, and the Archive's
GitHub repositories show no licence file [agent]. The check was not worked around.
Dropped: terms unverified, and a download script could not recreate the files.

### Internet Archive (archive.org): not cleared

The terms page returned no text to the fetch [agent]. The only items of interest are
raw OCR (see Wordsworth).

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
| Whitman, *Leaves of Grass* | 1855, Brooklyn. Scan-backed transcription from `Index:Leaves of Grass (1855).djvu`; index status "Proofread", not all pages validated; 12 poems as sub-pages [agent] | `en.wikisource.org/wiki/Leaves_of_Grass_(1855)` | Author d. 1892 [general]; page tagged PD-old | Wikisource | **use** | 12 poem sub-pages, listed in the manifest. Each passage records the scan page it was transcribed from. Proofread but not validated: one probable transcription slip was seen ("case" where the late text has "ease") and that passage was left out |
| Whitman, *Leaves of Grass* | 1855, Whitman Archive TEI | whitmanarchive.org | Underlying text PD | Not cleared | drop | See site terms above |
| Whitman, *Leaves of Grass* | Late text, edition unstated | Gutenberg #1322, `gutenberg.pglaf.org/1/3/2/1322/1322-0.txt`, 760,829 bytes | PD in USA | Gutenberg | **use**, with a caveat | Catalogue and front matter name no edition [agent]. The file's last book is "Good-Bye my Fancy" (Book XXXV) [file]. That annex joined *Leaves of Grass* in the 1891-92 edition [general], so the text follows that arrangement or a later reprint of it. Which printing is not established. The file also joins two verse lines in at least one place |
| Whitman, *Leaves of Grass* | 1882, Philadelphia, Rees Welsh (1881 text) | `en.wikisource.org/wiki/Leaves_of_Grass_(1882)` | Page tagged PD-old | Wikisource | drop | Marked "not proofread" [agent] |
| Whitman, *Leaves of Grass* | Unstated | Gutenberg #23979 | PD in USA | Gutenberg | drop | No edition statement [agent] |
| James, *The American* | Early text, edition unstated; file carries the date 1877 [agent] | Gutenberg #177, `gutenberg.pglaf.org/1/7/177/177-0.txt`, 794,196 bytes | Author d. 1916 [general]; PD in USA; PD under life+100 | Gutenberg | **use**, with a caveat | No transcriber's note. The title area reads "1877" [file]. The text differs from the New York Edition throughout and has American spelling, so it is an earlier text, but which printing (1877, 1879 or 1883 [general]) is not established |
| James, *The American* | New York Edition, vol. II, New York, Charles Scribner's Sons, 1907. Scan-backed; index "Done", all pages validated; 26 chapter sub-pages [agent] | `en.wikisource.org/wiki/The_American_(New_York:_Charles_Scribner's_Sons,_1907)` | Page tagged PD-old | Wikisource | **use** | 26 chapter sub-pages, listed in the manifest. Each passage records its scan pages. One transcription slip was seen ("o clock") and that passage was left out |
| James, *Roderick Hudson* | New York Edition, vol. I, 1907. Scan-backed, validated [agent] | `en.wikisource.org/wiki/Roderick_Hudson_(New_York:_Charles_Scribner's_Sons,_1907)` | Page tagged PD-old | Wikisource | drop | Clears, but the only early text (Gutenberg #176) states no edition and may be the 1879 revision. Held in reserve |
| James, *Daisy Miller* | 1879, first American book appearance, stated in the file [agent] | Gutenberg #208; also scan-backed on Wikisource | PD in USA | Gutenberg | drop | Clears, but no New York Edition transcription was found to pair it with |
| James, other tales and *The Portrait of a Lady* | New York Edition | Wikisource | | | drop | The relevant New York Edition volumes are not transcribed [agent] |
| Wordsworth, *The Prelude* | 1805 text, ed. E. de Selincourt, Oxford, 1926 (scan is the 1950 impression) | `archive.org/details/bwb_Y0-DHC-132` | First published 1926; editor d. 1943 [agent]. No rights statement on the item | Not cleared | drop | Raw OCR with the 1805 text, the 1850 text and the apparatus as separate blocks on each page; needs cleaning that cannot be checked cheaply |
| Wordsworth, *The Prelude* | 1805 text, Digital Library of India scan dated 1928 | `archive.org/details/in.ernet.dli.2015.227237` | Item says "In Public Domain"; date disputed by users [agent] | Not cleared | drop | Raw OCR, not read |
| Wordsworth, *The Prelude* | 1805 text, from de Selincourt 1933 | Representative Poetry Online | Reprinted by permission | Not cleared | drop | See site terms above |
| Wordsworth, *The Prelude* | 1850 text, in *Poetical Works*, ed. W. Knight, 1896, vol. 3 [page] | Gutenberg #12383 | Author d. 1850; PD in USA | Gutenberg | drop | The source clears, but there is no cleared 1805 text to pair it with. Not downloaded |

## Downloaded on 2026-11-14

| Source id | Files | Site | Size |
|---|---|---|---|
| `pg41445` | `41445-0.txt` | gutenberg.pglaf.org | 410,868 bytes |
| `pg42324` | `42324-0.txt` | gutenberg.pglaf.org | 438,367 bytes |
| `pg9622` | `9622-0.txt` | gutenberg.pglaf.org | 153,266 bytes |
| `pg29091` | `29091-0.txt` | gutenberg.pglaf.org | 1,208,449 bytes |
| `pg1322` | `1322-0.txt` | gutenberg.pglaf.org | 760,829 bytes |
| `pg177` | `177-0.txt` | gutenberg.pglaf.org | 794,196 bytes |
| `ws_log1855` | 12 rendered poem pages | en.wikisource.org API | 0.6 MB together |
| `ws_american1907` | 26 rendered chapter pages | en.wikisource.org API | 1.2 MB together |

`python3 -I src/download.py` recreates `data/raw/` and checks every file against the
manifest. Wikisource pages can be edited after the retrieval date; if one has changed,
the script reports a checksum mismatch.
