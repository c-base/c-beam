"""
parser for the index pages of the c-base artefact guide (cbag3).

the guide is a static site without a machine-readable list, so the artefacts
are read from the cards of its paginated index:

    <div class="... artifact-card" data-title="alien alarm" ...>
      <a href=/artefact/alien-alarm/> ...

and the way to the next page from

    <a class="pagination-next ..." href=/artefact/page/2/>
"""

from html.parser import HTMLParser


class ArtefactIndexParser(HTMLParser):
    def __init__(self):
        super().__init__()
        # (title, href) in page order
        self.artefacts = []
        self.next_page = None
        self._title = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get('class') or '').split()
        if tag == 'div' and 'artifact-card' in classes:
            self._title = (attrs.get('data-title') or '').strip()
        elif tag == 'a' and 'pagination-next' in classes:
            self.next_page = attrs.get('href') or None
        elif tag == 'a' and self._title is not None:
            # the first link inside a card is the artefact's page
            href = attrs.get('href')
            if href:
                # a card without a title is named after the last part of its path
                title = self._title or href.rstrip('/').rsplit('/', 1)[-1]
                self.artefacts.append((title, href))
            self._title = None


def parse_index(html):
    """the (title, href) pairs of one index page, and the href of the next page or None."""
    parser = ArtefactIndexParser()
    parser.feed(html)
    parser.close()
    return parser.artefacts, parser.next_page
