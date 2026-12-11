"""Delivery-format regressions for the human-facing Blog package."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from docx import Document
from docx.shared import Inches
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from validate_reader_package import validate, extract_faq_html, FAQ_BEGIN, FAQ_END


class ReaderPackageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.image = self.root / "sample.png"
        Image.new("RGB", (1200, 800), "#e5e5e5").save(self.image)
        self.png = self.image.read_bytes()
        self.fields = {
            "File name": "sample.png",
            "Purpose": "Show the sample part",
            "Use it here": "Article opening",
            "Alt text": "A sample part on a bench",
            "Title": "Sample Part",
            "Caption setting": "Visible",
            "Caption": "Sample part.",
            "Description": "An editorial sample part on a bench.",
        }
        self.samples = [{"filename":"sample.png", "path":self.image, "png":self.png, "fields":self.fields}]
        for index, color in ((2, "#bac9d9"), (3, "#dbc5b1")):
            path = self.root / f"sample-{index}.png"
            Image.new("RGB", (1200, 800), color).save(path)
            fields = dict(self.fields, **{"File name":path.name, "Alt text":f"Distinct sample part {index} on a bench"})
            self.samples.append({"filename":path.name,"path":path,"png":path.read_bytes(),"fields":fields})
        self.data = self._entries()
        self.contract = {
            "profile": "manual_blog_review",
            "brand": "PlasticHubs",
            "private_knowledge_included": False,
            "confidential_entries": [],
            "format_overrides": [],
            "entries": {name: self._entry(name, data) for name, data in self.data.items()},
            "images": [{"entry":"images/"+sample["filename"],"filename":sample["filename"],"fields":sample["fields"]} for sample in self.samples],
            "article_entry": "01_Illustrated_Article_EN.docx",
            "faq_entry": "03_FAQ_Accordion_EN.docx",
            "faq_html_sha256": hashlib.sha256(self._faq_html().encode("utf-8")).hexdigest(),
            "image_guide_entry": "04_Image_Fields_EN.docx",
            "faq_question_markers": ["Can this part be machined?"],
        }
        self.archive = self._zip(self.data)

    def _word(self, guide=False, article_text="Article body", article_image=False, image_width=6.1):
        doc = Document()
        doc.sections[0].left_margin = Inches(1)
        doc.sections[0].right_margin = Inches(1)
        if guide:
            for index, sample in enumerate(self.samples, 1):
                doc.add_heading(f"Image {index}: {sample['filename']}", level=1)
                doc.add_picture(str(sample['path']), width=Inches(2.5))
                table = doc.add_table(rows=0, cols=2)
                for key, value in sample['fields'].items():
                    row = table.add_row()
                    row.cells[0].text = key
                    row.cells[1].text = value
        else:
            doc.add_paragraph(article_text)
            if article_image:
                for sample in self.samples:
                    doc.add_picture(str(sample['path']), width=Inches(image_width))
        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    def _faq_html(self):
        return (
                '<style>.ph-article-faq__item{border:1px solid #ddd;margin:16px}'
                '.ph-article-faq__item summary{padding:20px}'
                '.ph-article-faq__icon::before{content:"+"}'
                '.ph-article-faq__item[open] .ph-article-faq__icon::before{content:"-"}'
                '.ph-article-faq__item summary::-webkit-details-marker{display:none}'
                '.ph-article-faq__item summary:focus-visible{outline:2px solid blue}'
                '@media(max-width:600px){.ph-article-faq__item summary{padding:16px}}</style>'
                '<section class="ph-article-faq">'
                + ''.join(
                    f'<details class="ph-article-faq__item"><summary>Can this part be machined? {i}'
                    '</summary><div class="ph-article-faq__answer"><p>Yes.</p></div></details>'
                    for i in range(3)
                )
                + '</section>'
            )

    def _faq_word(self, html=None, begin=FAQ_BEGIN, end=FAQ_END):
        doc = Document()
        doc.add_paragraph("使用说明：只复制标记之间的代码。 / Copy only the code between the markers.")
        doc.add_paragraph(begin)
        doc.add_paragraph(self._faq_html() if html is None else html)
        doc.add_paragraph(end)
        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()

    def _entries(self):
        data = {
            "05_Publishing_Guide.docx": self._word(article_text="发布说明 / Publishing instructions"),
            "01_Illustrated_Article_EN.docx": self._word(article_image=True),
            "02_Chinese_Review_Draft.docx": self._word(article_text="Chinese review"),
            "03_FAQ_Accordion_EN.docx": self._faq_word(),
            "04_Image_Fields_EN.docx": self._word(guide=True),
        }
        data.update({"images/"+sample['filename']:sample['png'] for sample in self.samples})
        return data

    def _zip(self, data):
        path = self.root / "package.zip"
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in data.items():
                archive.writestr(name, content)
        return path

    @staticmethod
    def _entry(name, data):
        return {"sha256": hashlib.sha256(data).hexdigest(), "format": Path(name).suffix.lower(), "purpose": "Test deliverable", "required": True}

    def test_complete_word_image_package_passes(self):
        self.assertEqual(validate(self.archive, self.contract)["status"], "PASS")

    def test_old_three_word_two_txt_default_is_rejected(self):
        self.data.pop("05_Publishing_Guide.docx")
        self.data.pop("03_FAQ_Accordion_EN.docx")
        self.data["README.txt"] = b"Legacy publishing guide"
        self.data["03_FAQ_Accordion_EN.txt"] = self._faq_html().encode("utf-8")
        self.contract["entries"] = {name:self._entry(name,data) for name,data in self.data.items()}
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError,"Default manual Blog files"):
            validate(self.archive,self.contract)

    def test_faq_word_preserves_exact_html_newlines_tabs_and_unicode(self):
        html = self._faq_html() + "\n\t<!-- literal − and punctuation: \" ' -->\n"
        self.assertEqual(extract_faq_html(self._faq_word(html)), html)

    def test_faq_word_requires_exact_separate_markers(self):
        for begin,end in [("missing",FAQ_END),(FAQ_BEGIN,"missing"),(FAQ_BEGIN,FAQ_BEGIN)]:
            with self.subTest(begin=begin,end=end), self.assertRaisesRegex(ValueError,"marker"):
                extract_faq_html(self._faq_word(begin=begin,end=end))

    def test_changed_faq_code_cannot_reuse_html_binding(self):
        name="03_FAQ_Accordion_EN.docx"
        self.data[name]=self._faq_word(self._faq_html().replace("Yes.","Changed answer."))
        self.contract["entries"][name]=self._entry(name,self.data[name])
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError,"bound exact HTML source"):
            validate(self.archive,self.contract)

    def test_even_declared_txt_override_cannot_reenter_default_package(self):
        name="README.txt"
        self.data[name]=b"Legacy text instructions"
        self.contract["entries"][name]=self._entry(name,self.data[name])
        self.contract["format_overrides"]=[{"entry":name,"extension":".txt","reason":"Fixture attempted default bypass","user_authorized":True}]
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError,"Word-only"):
            validate(self.archive,self.contract)

    def test_new_article_one_image_cannot_pass(self):
        self.contract['images'] = self.contract['images'][:1]
        with self.assertRaisesRegex(ValueError, 'at least three'):
            validate(self.archive, self.contract)

    def test_duplicate_image_bytes_cannot_pad_count(self):
        for name in ('images/sample-2.png', 'images/sample-3.png'):
            self.data[name] = self.png
            self.contract['entries'][name] = self._entry(name, self.png)
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, 'distinct file content'):
            validate(self.archive, self.contract)

    def test_alt_only_metadata_cannot_claim_complete_fields(self):
        self.contract['images'][0]['fields']={'Alt text':'A sample part'}
        with self.assertRaisesRegex(ValueError,'Complete per-image fields'):
            validate(self.archive,self.contract)

    def test_description_missing_from_contract_is_rejected(self):
        del self.contract['images'][0]['fields']['Description']
        with self.assertRaisesRegex(ValueError,'Complete per-image fields'):
            validate(self.archive,self.contract)

    def test_unreadable_chinese_word_is_rejected(self):
        buffer=io.BytesIO()
        with zipfile.ZipFile(buffer,'w') as z:z.writestr('not-word.txt','fixture')
        self.data['02_Chinese_Review_Draft.docx']=buffer.getvalue()
        self.contract['entries']['02_Chinese_Review_Draft.docx']=self._entry('02_Chinese_Review_Draft.docx',buffer.getvalue())
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError,'content is unreadable'):
            validate(self.archive,self.contract)

    def test_word_xml_only_zip_missing_opc_parts_is_rejected(self):
        name="02_Chinese_Review_Draft.docx"
        buffer=io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(self.data[name])) as original:
            document_xml=original.read("word/document.xml")
        with zipfile.ZipFile(buffer,"w") as malformed:
            malformed.writestr("word/document.xml",document_xml)
        self.data[name]=buffer.getvalue()
        self.contract["entries"][name]=self._entry(name,self.data[name])
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError,"cannot be opened as a valid DOCX package"):
            validate(self.archive,self.contract)

    def test_existing_article_retains_bound_single_image(self):
        self.samples = self.samples[:1]
        self.data = self._entries()
        self.contract['images'] = self.contract['images'][:1]
        self.contract['entries'] = {name:self._entry(name, data) for name,data in self.data.items()}
        original = self.root/'baseline.docx'
        original.write_bytes(self.data['01_Illustrated_Article_EN.docx'])
        self.contract['article_scope'] = 'EXISTING_ARTICLE_REVISION'
        self.contract['retained_image_baseline'] = {'path':original.name,'sha256':hashlib.sha256(original.read_bytes()).hexdigest()}
        self._zip(self.data)
        self.assertEqual(validate(self.archive, self.contract)['image_count'], 1)

    def test_retained_image_label_without_baseline_fails(self):
        self.contract['images'] = self.contract['images'][:1]
        self.contract['article_scope'] = 'EXISTING_ARTICLE_REVISION'
        with self.assertRaisesRegex(ValueError, 'at least three'):
            validate(self.archive, self.contract)

    def test_missing_chinese_review_fails(self):
        self._zip({name: value for name, value in self.data.items() if name != "02_Chinese_Review_Draft.docx"})
        with self.assertRaisesRegex(ValueError, "membership"):
            validate(self.archive, self.contract)

    def test_txt_image_fields_cannot_replace_word(self):
        guide = self.data.pop("04_Image_Fields_EN.docx")
        self.data["04_Image_Fields_EN.txt"] = guide
        self.contract["entries"] = {name: self._entry(name, data) for name, data in self.data.items()}
        self.contract["image_guide_entry"] = "04_Image_Fields_EN.txt"
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "Default manual Blog files"):
            validate(self.archive, self.contract)

    def test_internal_json_in_reader_zip_fails(self):
        self.data["internal-manifest.json"] = b"{}"
        self.contract["entries"]["internal-manifest.json"] = self._entry("internal-manifest.json", b"{}")
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "Extra reader files"):
            validate(self.archive, self.contract)

    def test_faq_mixed_into_article_fails(self):
        changed = self._word(article_text="Article body. Can this part be machined?", article_image=True)
        self.data["01_Illustrated_Article_EN.docx"] = changed
        self.contract["entries"]["01_Illustrated_Article_EN.docx"] = self._entry("01_Illustrated_Article_EN.docx", changed)
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "FAQ question mixed"):
            validate(self.archive, self.contract)

    def test_unstyled_native_details_faq_fails(self):
        faq = "<details><summary>Can this part be machined?</summary><p>Yes.</p></details>"
        self.data["03_FAQ_Accordion_EN.docx"] = self._faq_word(faq)
        self.contract["entries"]["03_FAQ_Accordion_EN.docx"] = self._entry("03_FAQ_Accordion_EN.docx", self.data["03_FAQ_Accordion_EN.docx"])
        self.contract["faq_html_sha256"] = hashlib.sha256(faq.encode("utf-8")).hexdigest()
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "self-contained card"):
            validate(self.archive, self.contract)

    def test_two_public_alt_values_fail(self):
        self.contract["images"][0]["fields"]["Media Library Alt"] = "A sample part"
        with self.assertRaisesRegex(ValueError, "one Alt text"):
            validate(self.archive, self.contract)

    def test_narrow_article_image_fails(self):
        changed = self._word(article_image=True, image_width=3.5)
        self.data["01_Illustrated_Article_EN.docx"] = changed
        self.contract["entries"]["01_Illustrated_Article_EN.docx"] = self._entry("01_Illustrated_Article_EN.docx", changed)
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "outside 90"):
            validate(self.archive, self.contract)

    def test_scoped_preservation_exception_reports_narrow_images(self):
        changed = self._word(article_image=True, image_width=3.5)
        self.data["01_Illustrated_Article_EN.docx"] = changed
        self.contract["entries"]["01_Illustrated_Article_EN.docx"] = self._entry("01_Illustrated_Article_EN.docx", changed)
        self.contract["image_layout_exception"] = {
            "scope": "preserve_existing_article_images",
            "reason": "User requested no edits to this existing article's images",
            "user_authorized": True,
        }
        self._zip(self.data)
        receipt = validate(self.archive, self.contract)
        self.assertEqual(receipt["status"], "PASS_WITH_KNOWN_IMAGE_LAYOUT_ISSUE")
        self.assertEqual(receipt["image_layout"]["status"], "KNOWN_NARROW_EXCEPTION")

    def test_image_guide_wrong_image_fails(self):
        self.data["images/sample.png"] = b"changed image"
        self.contract["entries"]["images/sample.png"] = self._entry("images/sample.png", b"changed image")
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "Embedded image does not match"):
            validate(self.archive, self.contract)

    def test_confidential_file_requires_matching_decision(self):
        name = "confidential/ptfe-reference.xlsx"
        data = b"example"
        self.data[name] = data
        self.contract["entries"][name] = self._entry(name, data)
        self.contract["format_overrides"] = [{"entry": name, "extension": ".xlsx", "reason": "User-requested confidential source", "user_authorized": True}]
        self.contract["confidential_entries"] = [name]
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "Confidential-knowledge decision"):
            validate(self.archive, self.contract)

    def test_unapproved_extra_file_fails_even_if_extension_allowed(self):
        self.data["scratch.txt"] = b"internal"
        self.contract["entries"]["scratch.txt"] = self._entry("scratch.txt", b"internal")
        self._zip(self.data)
        with self.assertRaisesRegex(ValueError, "Extra reader files"):
            validate(self.archive, self.contract)

    def test_generic_package_checks_declared_format_and_hash(self):
        self.data = {"report.pdf": b"pdf fixture"}
        self.contract = {
            "profile": "declared_reader_package",
            "private_knowledge_included": False,
            "confidential_entries": [],
            "format_overrides": [],
            "entries": {"report.pdf": self._entry("report.pdf", self.data["report.pdf"])},
        }
        self._zip(self.data)
        self.assertEqual(validate(self.archive, self.contract)["status"], "PASS")
        self.contract["entries"]["report.pdf"]["format"] = ".txt"
        with self.assertRaisesRegex(ValueError, "role/format"):
            validate(self.archive, self.contract)


if __name__ == "__main__":
    unittest.main()
