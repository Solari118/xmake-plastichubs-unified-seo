# WordPress Image Metadata Field Standard

## Evidence Boundary

- Google Image SEO recommends standard HTML image elements, descriptive filenames, relevant nearby text, and useful contextual alt text; it warns against keyword stuffing. CSS background images are not indexed as normal Google Images assets. Source: https://developers.google.com/search/docs/appearance/google-images
- W3C requires alt decisions to follow purpose and context: informative images convey essential information, functional images describe the action, and decorative images use an empty alt attribute. Source: https://www.w3.org/WAI/tutorials/images/
- WordPress defines Alternative Text as the image description for accessibility, Title as the attachment name, Caption as a brief explanation, and Description as a longer explanation. Source: https://wordpress.org/documentation/article/media-library-screen/
- WordPress REST media create/update endpoints expose `alt_text`, `title`, `caption`, and `description`. Source: https://developer.wordpress.org/rest-api/reference/media/
- WordPress Image blocks inherit Media Library alt by default but allow a page-instance override; captions may be displayed. Source: https://wordpress.org/documentation/article/image-block/
- Elementor can use the Media Library alt and can display no caption, the attachment caption, or a custom caption. Source: https://elementor.com/help/image-widget/

## Field Rules

| Field | Required rule | Publication behavior |
|---|---|---|
| Filename | For new files, use lowercase descriptive words joined by hyphens plus the real extension. Do not rename a live URL only for minor SEO benefit. | Small discovery/context signal; keep URLs stable. |
| `media_default_alt` | Describe the reusable visible meaning. Empty only for decorative images. | Default value stored on the attachment. |
| `page_instance_alt` | Describe the purpose in the specific page context. Empty only for decorative images. | Effective page-level value; verify rendered `<img alt>`. |
| Title | Human-readable asset label; no extension and no raw slug. | Primarily attachment/admin labeling; theme/plugin display is conditional. |
| Caption | Populate only when visible explanatory text benefits the reader and is approved in the design. | May render visibly in WordPress or Elementor. |
| `caption_policy` | `visible` requires a non-empty caption; `hidden` requires an empty caption. | Controls expected `<figcaption>` behavior. |
| Description | Record what the image shows, its purpose, and intended page/section without private paths or unsupported claims. | Usually attachment/admin context unless a theme/plugin renders it. |

## Classification Rules

- `informative`: alt communicates the essential visible information.
- `decorative`: both alt fields are empty strings; nearby content carries the meaning.
- `functional`: alt states the action or destination, not visual decoration.
- `complex`: alt gives the short takeaway; nearby text must provide the detailed explanation.
- `text`: alt includes only text necessary to the page purpose; avoid duplicating adjacent text.
- `group`: describe the group once and avoid redundant child-image announcements.

## Example

For an SLS production photograph in a depowdering section:

- Filename: `plastic-3d-printing-production-sls-depowdering.png`
- Alt: `Technician removing residual powder from SLS 3D-printed plastic parts in an enclosed depowdering station`
- Title: `SLS 3D Printing Depowdering`
- Caption, when visible and useful: `Residual powder is removed from SLS 3D-printed parts before inspection and finishing.`
- Description: `Plastic 3D printing production image showing post-build SLS depowdering inside an enclosed cleaning station. Intended for the PlasticHubs Plastic 3D Printing service page, production and post-processing section.`
