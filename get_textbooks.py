"""Downloads the 24 maths textbooks from their publishers, so that extract.py can read them.

    python get_textbooks.py

The books are marked "Not to be republished", so they are not in this repository. This script fetches them from the
Karnataka Textbook Society (KTBS) and NCERT and saves them in textbooks/ under the names books.py expects. A book that is
already in any *textbooks* folder is skipped, so it is safe to run again; a broken download resumes where it stopped.
Each file is checked against the copy we used. If a publisher has since changed a file, it is still saved, with a warning:
extract.py will read it, but problem and page numbers may differ from the ones in our evaluation.

  * Kannada medium, Classes 5 to 10, the bilingual Class 5 book, and English medium, Classes 9 and 10: KTBS, 2026-27.
  * English medium, Classes 6 to 8: NCERT's "Ganita Prakash", one PDF per chapter, joined into the two parts that match
    the Kannada edition. A joined file is never byte-identical, so each chapter and the page count are checked instead.
About 0.5 GB in all. Chapter files are kept in data/raw/ncert/ (git-ignored).
"""
import hashlib
import sys
import time
from pathlib import Path
from urllib.parse import quote

import certifi
import pymupdf
import requests

from books import ROOT, find_books

OUT = ROOT / "textbooks"
RAW = ROOT / "data" / "raw" / "ncert"
KTBS = "https://textbooks.karnataka.gov.in/uploads/Karnataka_Textbook_Society/2026-27 TEXTBOOKS/"
NCERT = "https://ncert.nic.in/textbook/pdf/"
# (class, part): (NCERT book code, chapters, pages of the joined file). Parts split as in the Kannada edition.
JOINED = {(6, 1): ("fegp1", range(1, 6), 179), (6, 2): ("fegp1", range(6, 11), 213),
          (7, 1): ("gegp1", range(1, 9), 313), (7, 2): ("gegp2", range(1, 8), 198),
          (8, 1): ("hegp1", range(1, 8), 247), (8, 2): ("hegp2", range(1, 8), 176)}
DIRECT = {  # file name: (path under KTBS, sha256 of the copy we used)
    "Kannada medium - Class 10 - Mathematics Part 1.pdf":
        ("10th STD/KANNADA MEDIUM TEXTBOOKS/10th Kannada Maths Part-1 2026-27.pdf",
         "67501150a552f2b1032704fda4738e2dcf91c7655fe318bc863d9bee4418a786"),
    "Kannada medium - Class 10 - Mathematics Part 2.pdf":
        ("10th STD/KANNADA MEDIUM TEXTBOOKS/10th Kannada Maths Part-2 2026-27.pdf",
         "6e4beeb43791541ea8514c91dad5c798a5345980bab3f80a0c447f019c2e84e3"),
    "Bilingual Kannada-English - Class 05 - Mathematics Part 1.pdf":
        ("5th STD/BILINGUAL TEXTBOOKS/5th K-E-B Maths Part-1 2026-27.pdf",
         "5a9e256942b38c89aa098d0fb15bbc88f3f030817b3eb9d41a2302a17208b6b6"),
    "Bilingual Kannada-English - Class 05 - Mathematics Part 2.pdf":
        ("5th STD/BILINGUAL TEXTBOOKS/5th K-E-B Maths Part-2 2026-27.pdf",
         "c88a7a65df8a143c46a6f370d29b103413d559e79cadf76e3bd585aa129bce1a"),
    "Kannada medium - Class 05 - Mathematics Part 1.pdf":
        ("5th STD/KANNADA MEDIUM TEXTBOOKS/5th Kannada Maths  Part-1 2026-27.pdf",
         "01ddddf370a3892cefc42e3c1427d47493e0a846d27462ad417e5fe8ce483a64"),
    "Kannada medium - Class 05 - Mathematics Part 2.pdf":
        ("5th STD/KANNADA MEDIUM TEXTBOOKS/5th Kannada Maths  Part-2 2026-27.pdf",
         "c520d4d9b7c2872e4efe0a55afec7e2bc26a3aebf9b320682f6a0f5691ef1bfa"),
    "Kannada medium - Class 06 - Mathematics Part 1.pdf":
        ("6th STD/KANNADA MEDIUM TEXTBOOKS/6th Kannada Maths Part 1 2026-27.pdf",
         "8b7823a90969720a0c707cf38c3ef6141d7ebc608da647af2da79de5faf585e1"),
    "Kannada medium - Class 06 - Mathematics Part 2.pdf":
        ("6th STD/KANNADA MEDIUM TEXTBOOKS/6th Kannada Maths Part 2 2026-27.pdf",
         "e73981b0e29d1710f6005de89c6ec4d4d470f8099b001b172f385a3ddd0bb043"),
    "Kannada medium - Class 07 - Mathematics Part 1.pdf":
        ("7th STD/KANNADA MEDIUM TEXTBOOKS/7th Kannada Maths Part - 1 2026-27.pdf",
         "28aec8c964561741ab6464671533e3a35a0d333fc2a02819dcbd630c6d1731c7"),
    "Kannada medium - Class 07 - Mathematics Part 2.pdf":
        ("7th STD/KANNADA MEDIUM TEXTBOOKS/7th Kannada Maths Part - 2 2026-27.pdf",
         "0093fc043c72f73f9b9ee95d4923e721385b78f43db4e40014c6202a568660aa"),
    "Kannada medium - Class 08 - Mathematics Part 1.pdf":
        ("8th STD/KANNADA MEDIUM TEXTBOOKS/8th Kannada Maths Part 1 2026-27.pdf",
         "90259050e763d99249fd0756d4c527514f9e0a4a22baf85a8032679561eaec6c"),
    "Kannada medium - Class 08 - Mathematics Part 2.pdf":
        ("8th STD/KANNADA MEDIUM TEXTBOOKS/8th Kannada Maths Part 2 2026-27.pdf",
         "72c0aa41cb76a8348f5207420891f6052d5bdfbc845f58eec09cec1dcff96ae7"),
    "Kannada medium - Class 09 - Mathematics Part 1.pdf":
        ("9th STD/KANNADA MEDIUM TEXTBOOKS/9th Kannada Maths Part-1 2026-27.pdf",
         "319b3bd8640edcb79835806ac0b0cf0c0977f2f36d6e9e6afc76c495a79b4f3e"),
    "Kannada medium - Class 09 - Mathematics Part 2.pdf":
        ("9th STD/KANNADA MEDIUM TEXTBOOKS/9th Kannada Maths Part-2 2026-27.pdf",
         "610285f7e3e4add6b3ff3195df4b195fdaada5aa8ed03dd233f29000cf7a7996"),
    "English medium - Class 09 - Mathematics Part 1.pdf":
        ("9th STD/ENGLISH MEDIUM TEXTBOOKS/9th English Maths Part - 1 2026-27.pdf",
         "fe2571fee91d53000677bcae6d547149e5ce6cc8a5e942ceb3e10dacc87874bf"),
    "English medium - Class 09 - Mathematics Part 2.pdf":
        ("9th STD/ENGLISH MEDIUM TEXTBOOKS/9th English Maths Part - 2 2026-27.pdf",
         "2931a1afa14f8a1e766175401493a5ad67a7ba8750ac6c9ae0fde8fc388dbc5a"),
    "English medium - Class 10 - Mathematics Part 1.pdf":
        ("10th STD/ENGLISH MEDIUM TEXTBOOKS/10th English Maths Part - 1 2026-27.pdf",
         "dfb8a6e722d00ace9f093f2dba3aec018781b2e136cdf541e684622e3bca3226"),
    "English medium - Class 10 - Mathematics Part 2.pdf":
        ("10th STD/ENGLISH MEDIUM TEXTBOOKS/10th English Maths Part - 2 2026-27.pdf",
         "788c2368065b045ca8298c6c2e14f0e81849780fb3fae6d573ddb733f565e1c2"),
}
CHAPTERS = {  # NCERT chapter file: sha256
    "fegp101": "9a2ff6ddbbd42bbd140a340c20ab27d4e7b8626148518acbb5adca7b93644347",
    "fegp102": "057f2a0a5e74afd850f2b8e41315d58fa2b9409fbd587f7d9b92a7420f190db1",
    "fegp103": "c33f3769dc238bf1593ae3bc16c8721d422fe4e57d79b18f085b1ed1669f9cdb",
    "fegp104": "8f7d28bab6f2108de771ff4a16c03a383b0e23a2f5699f8cf41915bbf0a921f2",
    "fegp105": "467aa97ca5a18533a7738ddd57020de3d322c63013018edd06714ac23436dabf",
    "fegp106": "f03f2030420f0f1aa173348bd4fbb3b133a4b8de93cb56db9f5085d5c03a4d53",
    "fegp107": "c142b8d472ced617817fb9986e73e44656a9d8c0693e80228f7e0a21d8817e12",
    "fegp108": "7c777e26cad8154b5bb55308c36cc47173084ad1ec1ad3c2f5a7cf863e132e53",
    "fegp109": "2a675ebe6523c343d88ae43ba173a8dabac2881e3caabeffa8d0379435f02f04",
    "fegp110": "2c286fb7a738c1f17824a338248b40ccaaf0733f6f37b356c6349e27e317f2ec",
    "gegp101": "5e2cc8878ff163c7a40bfce14fe322d590d6f6f326423f654a1ece84ef6db5d5",
    "gegp102": "3f9a4898905a8043a72c49f7c49e52658a0877dafdb277dc3d9c5f628d8cee99",
    "gegp103": "1c723a273318d9d7b146830ca1fd365af64b384c1290f363852ec63d4312642c",
    "gegp104": "34f6d4228ab4cff1f9804622aefd55518c6e4cf013acf2eaf5e5d92ebb3e333b",
    "gegp105": "0215377a79c8ca5e673fdef22c39aed98c9a92e3d9725b616e61b9a97fda25ed",
    "gegp106": "cad0c8c0d298550c6d9db0b855be037cee5af4856da286fc7fb4af7a8739a166",
    "gegp107": "e6c4aee5b9f7d24be24b999d0a52c04c9e977a9d48c9e577a8f93dade000e359",
    "gegp108": "649d566aabbdc5508096e279669edeb96c0cf9a03caa71933c383e2a80538034",
    "gegp201": "5c3bf1c0b399fb415696bd3edb2e9bb248806ff4359b81860e4d5985dc4b2e74",
    "gegp202": "f1fcfba8edb1fe7ae4007430b15777890ee77bc920f6fa3b9302c809a7d52011",
    "gegp203": "f2bcd34a7ea217badd90ebda2829c365b6a2dd0ce5f63dc11e7a1a6437f0093d",
    "gegp204": "de3ff27baad26a24ebfa498433bb12d184131f5cb0661ba9825707cdd65ee233",
    "gegp205": "08a56fb462cf4d0568f6e72db023ebafebd73aa72d61bbb65a1e9e1e0ddc953d",
    "gegp206": "3516883abf7943f4b33bb0880971542166672357f0cfbbee8c6dcb30dd9b0bbe",
    "gegp207": "d067e703f929400fba03a7d8606662003feeb3840fd9e538a0b85ce1ca823dea",
    "hegp101": "5bff054e99d47c7ef525a5a038f8d7304c7342e7b396752839d832fe431c8b7d",
    "hegp102": "400d905fd0cc06dfa66c13947b243a2f102086f91cef8dbb8cf2ac4352647fdc",
    "hegp103": "a7ff2708e1a325cd2883b551bfa080116b76a6828be2d0748f436d8c6b2f7e31",
    "hegp104": "6e5cc17aad981c1cfd2d494cdbe646a232c66d7e33e3fc9c41795b3eecd9773b",
    "hegp105": "be42c7861c9dd363df01c5173635cf4a44de1b7ef98942c0f439a3e45e4a9714",
    "hegp106": "e61e89b86b4a13a15b05ef419e140394b0604f243ae9d75e8dc1ff42cd0164a2",
    "hegp107": "fa57f58fe2e00e2fda965ff731677b6c98ec2f7d15f7c493761d7e64c78e9655",
    "hegp201": "86cfb50d292280dd30b5d8a70f62b060fd8496fdb7975e32d4eecbbe8050af37",
    "hegp202": "c4620bea2d56af50a6b759b34b6754863473c60a453548d0f791db7e1e9bfab6",
    "hegp203": "e863bec516556be8cfaa2c77d5f2ff5f6d0de03bae6f67908310d2563e2ebddc",
    "hegp204": "7ce5eee54576d367c51d59aea1985a55d8e0eba74434265a76d064b3b54214ef",
    "hegp205": "73a3818f47e42d5415cc4df82c21b4ade71ebaaea58238f329ce7d94ae451653",
    "hegp206": "24d0580fb1b50295626bdb9130654b9f8a7ae6e879eeccaa7f7fd8b8b6e80a5b",
    "hegp207": "a525f2c348fc53cf899189210da1b2a3a0c93e21310ad853bddf3df528e33a24",
}
NCERT_CHAIN = """\
-----BEGIN CERTIFICATE-----
MIICizCCAhGgAwIBAgIQXd1w3TH4AchcGGp6BLgK/jAKBggqhkjOPQQDAzAuMQsw
CQYDVQQGEwJVUzENMAsGA1UEChMESVNSRzEQMA4GA1UEAxMHUm9vdCBZRTAeFw0y
NTA5MDMwMDAwMDBaFw0yODA5MDIyMzU5NTlaMDMxCzAJBgNVBAYTAlVTMRYwFAYD
VQQKEw1MZXQncyBFbmNyeXB0MQwwCgYDVQQDEwNZRTEwdjAQBgcqhkjOPQIBBgUr
gQQAIgNiAAQHZVB1/mimla2hfSurylScjPMZaOJXLz/NnAc2sylm8WDyhU9Ccp+z
ASQi5vSwGGJjSGklkD9fdPR8GpyDIOIjCEfrnbt/v+ZSEPLLEGbaM6EccDbN7p9x
teIm2Avf+ryjge4wgeswDgYDVR0PAQH/BAQDAgGGMBMGA1UdJQQMMAoGCCsGAQUF
BwMBMBIGA1UdEwEB/wQIMAYBAf8CAQAwHQYDVR0OBBYEFLsgykcL/tflnPmPCSqj
jDdFsbzYMB8GA1UdIwQYMBaAFKPIJlqOoUzQNWP8myPIOq5W809WMDIGCCsGAQUF
BwEBBCYwJDAiBggrBgEFBQcwAoYWaHR0cDovL3llLmkubGVuY3Iub3JnLzATBgNV
HSAEDDAKMAgGBmeBDAECATAnBgNVHR8EIDAeMBygGqAYhhZodHRwOi8veWUuYy5s
ZW5jci5vcmcvMAoGCCqGSM49BAMDA2gAMGUCMQDgjUEahFT/h3DRakqiPZpLvPgf
Zwkt6K2EOMmh1nvEzl83eMLYcod4GCl3b0J1Nn0CMBNYmEQJb4CEG5WoOe7aRn/L
VKu6saHmHEynI7ysIPd8zQsK1HdmhlHKlw9Z5GpGvA==
-----END CERTIFICATE-----
-----BEGIN CERTIFICATE-----
MIICpjCCAiugAwIBAgIRAIchZfw0tuX7qK3Vs3BftTowCgYIKoZIzj0EAwMwTzEL
MAkGA1UEBhMCVVMxKTAnBgNVBAoTIEludGVybmV0IFNlY3VyaXR5IFJlc2VhcmNo
IEdyb3VwMRUwEwYDVQQDEwxJU1JHIFJvb3QgWDIwHhcNMjYwNTEzMDAwMDAwWhcN
MzIwOTAyMjM1OTU5WjAuMQswCQYDVQQGEwJVUzENMAsGA1UEChMESVNSRzEQMA4G
A1UEAxMHUm9vdCBZRTB2MBAGByqGSM49AgEGBSuBBAAiA2IABDwS/6vhrcVqcbBo
+wgdI3fwn9x7DNJJOY/lTOti0vkwuRN87RhEhTH17E7XyFjWsPYhIPt/wzOqxTd2
b+4ZJNy9ID04YywF9U5zasDVyGSNErVNtz8uSGh5izW87j77GaOB6zCB6DAOBgNV
HQ8BAf8EBAMCAQYwEwYDVR0lBAwwCgYIKwYBBQUHAwEwDwYDVR0TAQH/BAUwAwEB
/zAdBgNVHQ4EFgQUo8gmWo6hTNA1Y/ybI8g6rlbzT1YwHwYDVR0jBBgwFoAUfEKW
rt5LSDv6kviejM9ti6lyN5UwMgYIKwYBBQUHAQEEJjAkMCIGCCsGAQUFBzAChhZo
dHRwOi8veDIuaS5sZW5jci5vcmcvMBMGA1UdIAQMMAowCAYGZ4EMAQIBMCcGA1Ud
HwQgMB4wHKAaoBiGFmh0dHA6Ly94Mi5jLmxlbmNyLm9yZy8wCgYIKoZIzj0EAwMD
aQAwZgIxAMU19WCtmxVND8UHBZRoma49Z7jPs64Dma0eTu1OChVbB/2J7GV3nvYK
Ax54uk1G9QIxAO0miLVJu8PLNiXXXkiE/gsK3CTRTF/aeo4bMX42Zw40csRU6AC2
6hSW1/IWaas6dg==
-----END CERTIFICATE-----
"""
# ncert.nic.in does not send the intermediate certificates of its Let's Encrypt chain, so they are added here
# (public certificates). The chain is still checked up to a trusted root in certifi; nothing is switched off.


def ca_bundle() -> str:
    path = RAW / "ca_bundle.pem"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(Path(certifi.where()).read_text() + "\n" + NCERT_CHAIN)
    return str(path)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: Path, digest: str, verify=True) -> bool:
    """Saves url to dest, resuming after a break. Returns False if it could not be fetched as a PDF."""
    part = dest.with_name(dest.name + ".part")
    for attempt in range(8):
        have = part.stat().st_size if part.exists() else 0
        try:
            with requests.get(url, headers={"User-Agent": "Mozilla/5.0", "Range": f"bytes={have}-"}, stream=True,
                              timeout=60, verify=verify) as r:
                if r.status_code == 416:  # already complete
                    break
                r.raise_for_status()
                with open(part, "ab" if r.status_code == 206 else "wb") as f:
                    for block in r.iter_content(1 << 20):
                        f.write(block)
            break
        except requests.RequestException as e:
            print(f"  retrying ({e.__class__.__name__})", flush=True)
            time.sleep(2 * (attempt + 1))
    if not part.exists() or part.read_bytes()[:5] != b"%PDF-":
        print(f"FAILED {url}")
        part.unlink(missing_ok=True)
        return False
    if sha256(part) != digest:
        print(f"  WARNING: {dest.name} differs from the copy we used; the publisher may have changed it.")
    part.replace(dest)
    return True


def main():
    have = {b.path.name for b in find_books()}
    OUT.mkdir(exist_ok=True)
    failed = 0
    for name, (path, digest) in DIRECT.items():
        if name in have:
            continue
        print(f"KTBS   {name}", flush=True)
        failed += not download(KTBS + quote(path), OUT / name, digest)
    bundle = None
    for (cls, part), (code, chapters, pages) in JOINED.items():
        name = f"English medium - Class {cls:02d} - Mathematics Part {part}.pdf"
        if name in have:
            continue
        print(f"NCERT  {name}", flush=True)
        bundle = bundle or ca_bundle()
        files = []
        for c in chapters:
            f = RAW / f"{code}{c:02d}.pdf"
            if not (f.exists() and sha256(f) == CHAPTERS[f.stem]):
                download(NCERT + f.name, f, CHAPTERS[f.stem], verify=bundle)
            files.append(f)
        if not all(f.exists() for f in files):
            failed += 1
            continue
        book = pymupdf.open()
        for f in files:
            book.insert_pdf(pymupdf.open(f))
        if len(book) != pages:
            print(f"  WARNING: {len(book)} pages, expected {pages}; NCERT may have changed a chapter.")
        tmp = OUT / (name + ".part")
        book.save(tmp, garbage=1)
        tmp.replace(OUT / name)
    print(f"{len(find_books())} of 24 textbooks found." + (f" {failed} could not be downloaded; run again." if failed else
                                                           " Next: python extract.py"))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
