"""Front and back matter of a book sold on Amazon/KDP: what goes around the content.

Front: title, copyright (its verso), "belongs to", color test, welcome. Back: thank-you
with an honest-review request, "more books", about the author and the publisher.
Fixed wording is localized for every marketplace language the studio writes in.
"""

from __future__ import annotations

from dataclasses import dataclass

_STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "belongs_heading": "This book belongs to",
        "belongs_footer": "Grab your pencils or markers and enjoy!",
        "color_heading": "Color Test Page",
        "color_sub": "Test your markers and pencils here before coloring.",
        "rights": "All rights reserved.",
        "notice": (
            "No part of this publication may be reproduced, distributed or transmitted in any "
            "form or by any means without the prior written permission of the publisher, "
            "except for brief quotations in reviews."
        ),
        "personal_use": (
            "The pages of this book may be copied for the purchaser's personal, "
            "non-commercial use only."
        ),
        "published_by": "Published by {imprint}",
        "created_with": "Created with Criabooks",
        "thanks_title": "Thank you!",
        "thanks_text": "We hope you had a wonderful time with this book.",
        "review_ask": (
            "If you have a moment, please share your honest review on Amazon. "
            "It helps other readers find this book and helps us make new ones."
        ),
        "scan_review": "Scan to leave a review",
        "more_heading": "More books for you",
        "more_by": "Discover more books by {name}.",
        "scan_more": "Scan to see more books",
        "about_author": "About the author",
        "about_publisher": "About the publisher",
        "publisher_text": (
            "{imprint} creates illustrated books, coloring books and activity books "
            "for readers of all ages."
        ),
        "dedication": "Dedication",
        "contents": "Contents",
    },
    "pt": {
        "belongs_heading": "Este livro pertence a",
        "belongs_footer": "Pegue seus lápis ou marcadores e divirta-se!",
        "color_heading": "Página de Teste de Cores",
        "color_sub": "Teste seus marcadores e lápis aqui antes de começar a colorir.",
        "rights": "Todos os direitos reservados.",
        "notice": (
            "Nenhuma parte desta publicação pode ser reproduzida, distribuída ou transmitida "
            "por qualquer forma ou meio sem a autorização prévia, por escrito, da editora, "
            "exceto em breves citações em resenhas."
        ),
        "personal_use": (
            "As páginas deste livro podem ser copiadas apenas para uso pessoal e não "
            "comercial de quem o comprou."
        ),
        "published_by": "Publicado por {imprint}",
        "created_with": "Criado com Criabooks",
        "thanks_title": "Obrigado!",
        "thanks_text": "Esperamos que você tenha se divertido muito com este livro.",
        "review_ask": (
            "Se puder, deixe sua avaliação sincera na Amazon. Ela ajuda outros leitores a "
            "encontrar este livro e nos ajuda a criar novos."
        ),
        "scan_review": "Escaneie para avaliar",
        "more_heading": "Mais livros para você",
        "more_by": "Conheça outros livros de {name}.",
        "scan_more": "Escaneie para ver mais livros",
        "about_author": "Sobre o autor",
        "about_publisher": "Sobre a editora",
        "publisher_text": (
            "{imprint} cria livros ilustrados, livros de colorir e de atividades "
            "para leitores de todas as idades."
        ),
        "dedication": "Dedicatória",
        "contents": "Sumário",
    },
    "es": {
        "belongs_heading": "Este libro pertenece a",
        "belongs_footer": "¡Toma tus lápices o rotuladores y diviértete!",
        "color_heading": "Página de prueba de colores",
        "color_sub": "Prueba aquí tus rotuladores y lápices antes de colorear.",
        "rights": "Todos los derechos reservados.",
        "notice": (
            "Ninguna parte de esta publicación puede ser reproducida, distribuida o "
            "transmitida en cualquier forma o por cualquier medio sin el permiso previo y "
            "por escrito de la editorial, salvo breves citas en reseñas."
        ),
        "personal_use": (
            "Las páginas de este libro pueden copiarse únicamente para uso personal y no "
            "comercial del comprador."
        ),
        "published_by": "Publicado por {imprint}",
        "created_with": "Creado con Criabooks",
        "thanks_title": "¡Gracias!",
        "thanks_text": "Esperamos que hayas disfrutado mucho de este libro.",
        "review_ask": (
            "Si tienes un momento, comparte tu opinión sincera en Amazon. Ayuda a otros "
            "lectores a encontrar este libro y nos ayuda a crear otros nuevos."
        ),
        "scan_review": "Escanea para dejar tu opinión",
        "more_heading": "Más libros para ti",
        "more_by": "Descubre más libros de {name}.",
        "scan_more": "Escanea para ver más libros",
        "about_author": "Sobre el autor",
        "about_publisher": "Sobre la editorial",
        "publisher_text": (
            "{imprint} crea libros ilustrados, libros para colorear y de actividades "
            "para lectores de todas las edades."
        ),
        "dedication": "Dedicatoria",
        "contents": "Índice",
    },
    "fr": {
        "belongs_heading": "Ce livre appartient à",
        "belongs_footer": "Prends tes crayons ou tes feutres et amuse-toi !",
        "color_heading": "Page de test des couleurs",
        "color_sub": "Teste tes feutres et tes crayons ici avant de colorier.",
        "rights": "Tous droits réservés.",
        "notice": (
            "Aucune partie de cette publication ne peut être reproduite, distribuée ou "
            "transmise sous quelque forme ou par quelque moyen que ce soit sans "
            "l'autorisation écrite préalable de l'éditeur, sauf pour de courtes citations "
            "dans des critiques."
        ),
        "personal_use": (
            "Les pages de ce livre peuvent être copiées uniquement pour un usage personnel "
            "et non commercial de l'acheteur."
        ),
        "published_by": "Publié par {imprint}",
        "created_with": "Créé avec Criabooks",
        "thanks_title": "Merci !",
        "thanks_text": "Nous espérons que tu as passé un excellent moment avec ce livre.",
        "review_ask": (
            "Si vous avez un instant, partagez votre avis sincère sur Amazon. Il aide "
            "d'autres lecteurs à trouver ce livre et nous aide à en créer de nouveaux."
        ),
        "scan_review": "Scannez pour laisser un avis",
        "more_heading": "D'autres livres pour toi",
        "more_by": "Découvrez d'autres livres de {name}.",
        "scan_more": "Scannez pour voir d'autres livres",
        "about_author": "À propos de l'auteur",
        "about_publisher": "À propos de l'éditeur",
        "publisher_text": (
            "{imprint} crée des livres illustrés, des livres de coloriage et d'activités "
            "pour les lecteurs de tous âges."
        ),
        "dedication": "Dédicace",
        "contents": "Sommaire",
    },
    "it": {
        "belongs_heading": "Questo libro appartiene a",
        "belongs_footer": "Prendi matite o pennarelli e divertiti!",
        "color_heading": "Pagina di prova colori",
        "color_sub": "Prova qui pennarelli e matite prima di colorare.",
        "rights": "Tutti i diritti riservati.",
        "notice": (
            "Nessuna parte di questa pubblicazione può essere riprodotta, distribuita o "
            "trasmessa in qualsiasi forma o con qualsiasi mezzo senza il permesso scritto "
            "dell'editore, salvo brevi citazioni nelle recensioni."
        ),
        "personal_use": (
            "Le pagine di questo libro possono essere copiate solo per uso personale e non "
            "commerciale dell'acquirente."
        ),
        "published_by": "Pubblicato da {imprint}",
        "created_with": "Creato con Criabooks",
        "thanks_title": "Grazie!",
        "thanks_text": "Speriamo che ti sia divertito tantissimo con questo libro.",
        "review_ask": (
            "Se hai un momento, lascia la tua recensione sincera su Amazon. Aiuta altri "
            "lettori a trovare questo libro e aiuta noi a crearne di nuovi."
        ),
        "scan_review": "Scansiona per lasciare una recensione",
        "more_heading": "Altri libri per te",
        "more_by": "Scopri altri libri di {name}.",
        "scan_more": "Scansiona per vedere altri libri",
        "about_author": "L'autore",
        "about_publisher": "L'editore",
        "publisher_text": (
            "{imprint} crea libri illustrati, libri da colorare e di attività "
            "per lettori di tutte le età."
        ),
        "dedication": "Dedica",
        "contents": "Indice",
    },
    "de": {
        "belongs_heading": "Dieses Buch gehört",
        "belongs_footer": "Schnapp dir deine Stifte und viel Spaß!",
        "color_heading": "Farbtestseite",
        "color_sub": "Teste hier deine Stifte, bevor du mit dem Ausmalen beginnst.",
        "rights": "Alle Rechte vorbehalten.",
        "notice": (
            "Kein Teil dieser Veröffentlichung darf ohne vorherige schriftliche Genehmigung "
            "des Verlags in irgendeiner Form oder mit irgendwelchen Mitteln vervielfältigt, "
            "verbreitet oder übertragen werden, ausgenommen kurze Zitate in Rezensionen."
        ),
        "personal_use": (
            "Die Seiten dieses Buches dürfen nur für den persönlichen, nicht kommerziellen "
            "Gebrauch des Käufers kopiert werden."
        ),
        "published_by": "Veröffentlicht von {imprint}",
        "created_with": "Erstellt mit Criabooks",
        "thanks_title": "Danke!",
        "thanks_text": "Wir hoffen, du hattest viel Freude mit diesem Buch.",
        "review_ask": (
            "Wenn du einen Moment Zeit hast, teile deine ehrliche Bewertung auf Amazon. "
            "Sie hilft anderen Lesern, dieses Buch zu finden, und uns, neue zu gestalten."
        ),
        "scan_review": "Scannen und bewerten",
        "more_heading": "Mehr Bücher für dich",
        "more_by": "Entdecke weitere Bücher von {name}.",
        "scan_more": "Scannen für weitere Bücher",
        "about_author": "Über den Autor",
        "about_publisher": "Über den Verlag",
        "publisher_text": (
            "{imprint} gestaltet illustrierte Bücher, Malbücher und Beschäftigungsbücher "
            "für Leser jeden Alters."
        ),
        "dedication": "Widmung",
        "contents": "Inhalt",
    },
    "ja": {
        "belongs_heading": "この本の持ち主",
        "belongs_footer": "色えんぴつやマーカーを用意して楽しもう！",  # noqa: RUF001 (Japanese punctuation)
        "color_heading": "色ためしページ",
        "color_sub": "ぬる前に、ここでマーカーや色えんぴつをためしてみよう。",
        "rights": "無断転載・複製を禁じます。",
        "notice": (
            "本書の一部または全部を、出版社の書面による事前の許可なく、いかなる形式・方法に"
            "おいても複製、配布、送信することを禁じます。ただし、書評での短い引用は除きます。"
        ),
        "personal_use": "本書のページは、購入者の個人的かつ非営利の利用に限り複製できます。",
        "published_by": "発行：{imprint}",  # noqa: RUF001
        "created_with": "Criabooks で制作",
        "thanks_title": "ありがとう！",  # noqa: RUF001
        "thanks_text": "この本を楽しんでもらえたらうれしいです。",
        "review_ask": (
            "よろしければ、Amazon で率直なレビューをお寄せください。ほかの読者がこの本を"
            "見つける助けになり、新しい本づくりの励みになります。"
        ),
        "scan_review": "スキャンしてレビューを書く",
        "more_heading": "ほかの本もどうぞ",
        "more_by": "{name} のほかの本もご覧ください。",
        "scan_more": "スキャンしてほかの本を見る",
        "about_author": "著者について",
        "about_publisher": "出版社について",
        "publisher_text": "{imprint} は、あらゆる年齢の読者に向けて絵本、ぬりえ、ワークブックを制作しています。",
        "dedication": "献辞",
        "contents": "目次",
    },
}

DEFAULT_IMPRINT = "Criabooks"


def lang_key(language: str) -> str:
    key = (language or "en").lower().split("-")[0].split("_")[0]
    return key if key in _STRINGS else "en"


def text(language: str, key: str, **values: str) -> str:
    """Fixed wording in the book language (English when the language has no table)."""
    template = _STRINGS[lang_key(language)].get(key) or _STRINGS["en"][key]
    return template.format(**values) if values else template


@dataclass(frozen=True)
class CopyrightInfo:
    title: str
    holder: str
    year: int
    imprint: str = ""
    isbn: str = ""
    personal_use: bool = False  # coloring/activity pages the buyer may copy at home


@dataclass(frozen=True)
class TextPage:
    title: str
    text: str


@dataclass(frozen=True)
class BookMatter:
    """Everything around the content. Each page appears only when its data is present."""

    language: str
    copyright: CopyrightInfo | None = None
    welcome: TextPage | None = None
    thanks: TextPage | None = None
    review_url: str = ""
    more_books_url: str = ""
    author: str = ""
    author_bio: str = ""
    about: bool = False
    imprint: str = ""

    @property
    def publisher_name(self) -> str:
        return self.imprint.strip() or DEFAULT_IMPRINT

    def back_kinds(self) -> list[str]:
        kinds: list[str] = []
        if self.thanks is not None:
            kinds.append("thanks")
        if self.more_books_url.strip():
            kinds.append("more_books")
        if self.about:
            kinds.append("about")
        return kinds
