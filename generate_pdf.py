#!/usr/bin/env python3
"""
Generiert die Prüfmodus-Karte v1.4.0 als druckbares PDF (2 Seiten, A4).
Layout nach Referenz-PDF: Prompts links, QR-Codes rechts daneben.
Abhängigkeit: pip install reportlab qrcode[pil]
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, Image
)
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pathlib import Path
import os
import qrcode


# --- Font-Setup ---
def register_unicode_fonts():
    """Registriert eine Unicode-fähige Schrift (unterstützt Umlaute)."""
    search_paths = [
        r"C:\Windows\Fonts",
        os.path.join(os.path.dirname(__file__), 'fonts'),
        os.path.join(os.sys.prefix, 'Library', 'share', 'fonts', 'truetype', 'dejavu'),
    ]
    for base in search_paths:
        regular = os.path.join(base, 'DejaVuSans.ttf')
        bold = os.path.join(base, 'DejaVuSans-Bold.ttf')
        oblique = os.path.join(base, 'DejaVuSans-Oblique.ttf')
        bold_oblique = os.path.join(base, 'DejaVuSans-BoldOblique.ttf')
        if os.path.exists(regular) and os.path.exists(bold):
            pdfmetrics.registerFont(TTFont('UniSans', regular))
            pdfmetrics.registerFont(TTFont('UniSans-Bold', bold))
            pdfmetrics.registerFont(TTFont('UniSans-Oblique', oblique if os.path.exists(oblique) else regular))
            pdfmetrics.registerFont(TTFont('UniSans-BoldOblique', bold_oblique if os.path.exists(bold_oblique) else bold))
            from reportlab.pdfbase.pdfmetrics import registerFontFamily
            registerFontFamily('UniSans', normal='UniSans', bold='UniSans-Bold',
                             italic='UniSans-Oblique', boldItalic='UniSans-BoldOblique')
            return 'UniSans'
    # Fallback: Arial (Windows)
    arial = os.path.join(r"C:\Windows\Fonts", "arial.ttf")
    arialbd = os.path.join(r"C:\Windows\Fonts", "arialbd.ttf")
    ariali = os.path.join(r"C:\Windows\Fonts", "ariali.ttf")
    arialbi = os.path.join(r"C:\Windows\Fonts", "arialbi.ttf")
    if os.path.exists(arial) and os.path.exists(arialbd):
        pdfmetrics.registerFont(TTFont('UniSans', arial))
        pdfmetrics.registerFont(TTFont('UniSans-Bold', arialbd))
        pdfmetrics.registerFont(TTFont('UniSans-Oblique', ariali if os.path.exists(ariali) else arial))
        pdfmetrics.registerFont(TTFont('UniSans-BoldOblique', arialbi if os.path.exists(arialbi) else arialbd))
        from reportlab.pdfbase.pdfmetrics import registerFontFamily
        registerFontFamily('UniSans', normal='UniSans', bold='UniSans-Bold',
                         italic='UniSans-Oblique', boldItalic='UniSans-BoldOblique')
        return 'UniSans'
    print("WARNUNG: Keine Unicode-Schrift gefunden.")
    return 'Helvetica'


FONT = register_unicode_fonts()
FONT_B = f'{FONT}-Bold' if FONT == 'UniSans' else 'Helvetica-Bold'
FONT_I = f'{FONT}-Oblique' if FONT == 'UniSans' else 'Helvetica-Oblique'

# Farben
ACCENT = HexColor('#1a1a2e')
GREEN = HexColor('#2d6a4f')
YELLOW = HexColor('#b5830b')
RED = HexColor('#9b2226')
GREY = HexColor('#666666')
LIGHT_GREEN = HexColor('#d8f3dc')
LIGHT_YELLOW = HexColor('#fff3cd')
LIGHT_RED = HexColor('#f8d7da')
LIGHT_BLUE = HexColor('#e8f4fd')
TEXT_LIGHT = HexColor('#e0e0e0')

# Styles
TITLE = ParagraphStyle('Title', fontSize=17, fontName=FONT_B, textColor=ACCENT, spaceAfter=1*mm)
SUBTITLE = ParagraphStyle('Subtitle', fontSize=9, fontName=FONT, textColor=GREY, spaceAfter=4*mm)
H2 = ParagraphStyle('H2', fontSize=11, fontName=FONT_B, textColor=ACCENT, spaceBefore=4*mm, spaceAfter=2*mm)
BODY = ParagraphStyle('Body', fontSize=8.5, fontName=FONT, leading=11.5, textColor=black)
BODY_SMALL = ParagraphStyle('BodySmall', fontSize=7.5, fontName=FONT, leading=10, textColor=GREY)
MONO = ParagraphStyle('Mono', fontSize=7.5, fontName=FONT, leading=9.5, textColor=TEXT_LIGHT, backColor=ACCENT,
                       borderWidth=0, borderPadding=5, spaceBefore=0, spaceAfter=0)
QUOTE = ParagraphStyle('Quote', fontSize=8, fontName=FONT_I, leading=10, textColor=GREY,
                        leftIndent=8*mm, spaceBefore=1.5*mm, spaceAfter=1.5*mm)
INFO = ParagraphStyle('Info', fontSize=8, fontName=FONT, leading=10.5, textColor=black, backColor=LIGHT_BLUE,
                       borderWidth=0, borderPadding=5, spaceBefore=1.5*mm, spaceAfter=1.5*mm)
REF = ParagraphStyle('Ref', fontSize=7, fontName=FONT, leading=9, textColor=GREY, spaceBefore=0.5*mm)

# QR-Code Größen
QR_PROMPT = 28*mm     # QR neben Prompt 1
QR_PROMPT2 = 32*mm    # QR neben Prompt 2 (größer wegen ERROR_CORRECT_L)
QR_HEADER = 22*mm     # QR oben rechts (PWA-Link)


def make_qr(data, filename, output_dir):
    """Generiert QR-Code als PNG-Datei, gibt Pfad zurück."""
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M,
                         box_size=15, border=1)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    path = os.path.join(output_dir, filename)
    img.save(path, format='PNG')
    return path


def make_qr_dense(data, filename, output_dir):
    """Generiert QR-Code mit ERROR_CORRECT_L für lange Texte (>800 Zeichen).
    Niedrigere Fehlerkorrektur = mehr Kapazität = weniger Module pro Zeichen."""
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_L,
                         box_size=15, border=1)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    path = os.path.join(output_dir, filename)
    img.save(path, format='PNG')
    return path


def build_pdf(output_path):
    doc = SimpleDocTemplate(
        str(output_path), pagesize=A4,
        leftMargin=14*mm, rightMargin=14*mm,
        topMargin=10*mm, bottomMargin=10*mm,
    )
    story = []
    W = A4[0] - 28*mm
    out_dir = os.path.dirname(str(output_path)) or '.'

    # --- QR-Codes generieren ---
    pwa_url = 'https://jako-odyc.github.io/pruefmodus-karte/'

    prompt1_text = (
        'Ab jetzt prüfst du nur. Du erzeugst nichts Neues.\n\n'
        'Regeln:\n'
        '1. Arbeite nur mit dem, was ich dir gebe. Nichts ergänzen, nichts umschreiben.\n'
        '2. Bevor du antwortest: Was tue ich gerade — vergleichen, Unterschiede suchen, '
        'Lücken finden oder zusammenführen? Sag es mir kurz.\n'
        '3. Unterschiedliche Aussagen bleiben nebeneinander stehen. Nicht glätten, nicht zusammenfassen.\n'
        '4. Wenn etwas unklar ist: Sag "unklar", statt es plausibel zu machen.\n'
        '5. Du lieferst Befunde, keine Lösungen. Ich entscheide.\n\n'
        'Wenn ich sage "fertig" oder die Prüfung abgeschlossen ist, frage:\n'
        '"Soll ich ein Übergabeprotokoll für ein neues Fenster erstellen?"\n'
        'Falls ja:\n'
        '1. ORIGINALTEXTE (vollständig, unverändert)\n'
        '2. BEFUNDE (was wurde festgestellt?)\n'
        '3. UNKLAR (was konnte nicht geprüft werden?)\n'
        '4. OFFEN FÜR ENTSCHEIDUNG (was muss im neuen Fenster geklärt werden?)\n'
        'Keine Zusammenfassung. Keine Umschreibung. Nur strukturierte Übergabe.\n\n'
        'Dieses Fenster bleibt im Prüfmodus.\n'
        'Für normales Arbeiten: neues Fenster öffnen.\n\n'
        'Wenn du bereit bist, antworte nur: "Verstanden. Gib mir das Material."'
    )

    prompt2_text = (
        'Diagnoseauftrag:\n\n'
        'Gegenstand: [WAS GEPRÜFT WERDEN SOLL]\n\n'
        'Aufgabe (eine auswählen):\n'
        '- Prüfen (Was ist auffällig, unklar oder problematisch?)\n'
        '- Unterschiede zeigen (Wo weichen die Quellen voneinander ab?)\n'
        '- Lücken finden (Was fehlt gegenüber [Referenz]?)\n'
        '- Nebeneinander stellen (Strukturierter Vergleich, keine Zusammenführung)\n\n'
        'Liefere für jeden Befund:\n'
        '- Was ist der Befund?\n'
        '- Wie sicher bist du? (sicher / teilweise sicher / unsicher)\n'
        '- Was kannst du NICHT beurteilen?\n\n'
        'Keine Verbesserungsvorschläge. Keine Zusammenfassung. Nur Diagnose.\n\n'
        'Nach der Diagnose frage:\n'
        '"Soll ich ein Übergabeprotokoll für ein neues Fenster erstellen?"\n\n'
        'Falls ja, erstelle es so:\n'
        '1. ORIGINALTEXTE (vollständig, unverändert)\n'
        '2. BEFUNDE (was wurde festgestellt?)\n'
        '3. UNKLAR (was konnte nicht geprüft werden?)\n'
        '4. OFFEN FÜR ENTSCHEIDUNG (was muss im neuen Fenster entschieden werden?)\n'
        'Keine Zusammenfassung. Keine Umschreibung. Nur strukturierte Übergabe.'
    )

    # QR oben rechts = PWA (jako-odyc.github.io)
    qr_header_path = make_qr(pwa_url, '_qr_header.png', out_dir)
    qr_prompt1_path = make_qr(prompt1_text, '_qr_prompt1.png', out_dir)
    # Prompt 2 ist lang (929 Zeichen) → ERROR_CORRECT_L für maximale Kapazität
    qr_prompt2_path = make_qr_dense(prompt2_text, '_qr_prompt2.png', out_dir)
    qr_pwa_path = make_qr(pwa_url, '_qr_pwa.png', out_dir)

    # ========== SEITE 1 ==========

    # Titel + GitHub-QR oben rechts
    qr_gh_img = Image(qr_header_path, width=QR_HEADER, height=QR_HEADER)
    title_data = [
        [Paragraph('Prüfmodus-Karte', TITLE), qr_gh_img],
        [Paragraph('KI-Validierung | Kurzreferenz v1.4.0 | OdyC', SUBTITLE), ''],
    ]
    title_table = Table(title_data, colWidths=[W - QR_HEADER - 2*mm, QR_HEADER + 2*mm])
    title_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('SPAN', (1, 0), (1, 1)),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(title_table)

    # --- Schritt 1 ---
    story.append(Paragraph('SCHRITT 1 — Prüfmodus einschalten', H2))
    story.append(Paragraph(
        'In ein <b>neues, eigenes KI-Fenster</b> eingeben. Nicht in denselben Chat, in dem Inhalte erzeugt wurden.',
        BODY))

    # Prompt 1 (links) + QR (rechts)
    prompt1_html = prompt1_text.replace('\n', '<br/>')
    qr_p1_img = Image(qr_prompt1_path, width=QR_PROMPT, height=QR_PROMPT)

    prompt_col_w = W - QR_PROMPT - 4*mm
    qr_col_w = QR_PROMPT + 4*mm

    p1_data = [
        [Paragraph(prompt1_html, MONO), qr_p1_img],
    ]
    p1_table = Table(p1_data, colWidths=[prompt_col_w, qr_col_w])
    p1_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (0, 0), 'TOP'),
        ('VALIGN', (1, 0), (1, 0), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('BACKGROUND', (0, 0), (0, 0), ACCENT),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (0, 0), 0),
        ('RIGHTPADDING', (0, 0), (0, 0), 0),
        ('LEFTPADDING', (1, 0), (1, 0), 3*mm),
        ('RIGHTPADDING', (1, 0), (1, 0), 0),
    ]))
    story.append(Spacer(1, 1.5*mm))
    story.append(p1_table)
    story.append(Spacer(1, 1.5*mm))

    story.append(Paragraph(
        '<b>Erwartete Antwort:</b> "Verstanden. Gib mir das Material." — '
        'Wenn stattdessen Vorschläge kommen: Modus nicht akzeptiert. Nochmal setzen oder Modell wechseln.',
        BODY_SMALL))

    # --- Ablauf ---
    story.append(Paragraph('ABLAUF — In 5 Schritten', H2))
    steps = [
        ['1', '<b>Material sammeln</b> — einen Text, zwei KI-Antworten, oder mehrere Quellen'],
        ['2', '<b>Neues Fenster öffnen</b> — eine andere KI als Prüfer, Prompt oben eingeben'],
        ['3', '<b>Bestätigung abwarten</b> — erst wenn "Verstanden" kommt, weitermachen'],
        ['4', '<b>Material eingeben</b> — gekennzeichnet: Text, Antwort A, Antwort B, Antwort C ...'],
        ['5', '<b>Diagnoseauftrag geben</b> — siehe Rückseite (Schritt 2)'],
    ]
    sn = ParagraphStyle('SN', fontSize=9, fontName=FONT_B, textColor=white, alignment=TA_CENTER)
    st = ParagraphStyle('ST', fontSize=8.5, fontName=FONT, leading=11, textColor=black)
    step_data = [[Paragraph(f'<b>{s[0]}</b>', sn), Paragraph(s[1], st)] for s in steps]
    step_table = Table(step_data, colWidths=[7*mm, W - 7*mm])
    step_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), ACCENT),
        ('TEXTCOLOR', (0, 0), (0, -1), white),
        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('LEFTPADDING', (1, 0), (1, -1), 3*mm),
    ]))
    story.append(step_table)
    story.append(Paragraph('"Die Qualität entsteht nicht durch die KI, sondern durch den Auftrag an sie."', QUOTE))

    # --- KI Profile ---
    story.append(Paragraph('KI-PROFILE — Wer kann was?', H2))

    kh = ParagraphStyle('KH', fontSize=7.5, fontName=FONT_B, textColor=white)
    kc = ParagraphStyle('KC', fontSize=7.5, fontName=FONT, leading=9.5, textColor=black)
    ki_data = [
        [Paragraph('KI', kh), Paragraph('Rolle', kh), Paragraph('Stärke', kh), Paragraph('Eignung', kh)],
        [Paragraph('Claude', kc), Paragraph('Reflektierter Prüfer', kc),
         Paragraph('Widersprüche, Annahmen', kc), Paragraph('Prüfer +', kc)],
        [Paragraph('ChatGPT', kc), Paragraph('Strukturierter Redakteur', kc),
         Paragraph('Zusammenfassungen, Texte', kc), Paragraph('Kreativer + Prüfer -', kc)],
        [Paragraph('DeepSeek', kc), Paragraph('Direkter Spezialist', kc),
         Paragraph('Logik, Technik, Fehler', kc), Paragraph('Prüfer +', kc)],
        [Paragraph('Gemini', kc), Paragraph('Breiter Wissenssammler', kc),
         Paragraph('Querverbindungen, Delta', kc), Paragraph('Kreativer +', kc)],
        [Paragraph('Kimi', kc), Paragraph('Stabiler Mitläufer', kc),
         Paragraph('Akzeptiert Prüfrolle', kc), Paragraph('Bedingt', kc)],
        [Paragraph('Perplexity', kc), Paragraph('Recherche-Vergleicher', kc),
         Paragraph('Quellenvergleich, Faktencheck', kc), Paragraph('Vergleich + Prüfmodus -', kc)],
    ]
    ki_table = Table(ki_data, colWidths=[W*0.13, W*0.25, W*0.32, W*0.30])
    ki_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), ACCENT),
        ('TEXTCOLOR', (0, 0), (-1, 0), white),
        ('TOPPADDING', (0, 0), (-1, -1), 1.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1.5),
        ('GRID', (0, 0), (-1, -1), 0.4, GREY),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [white, HexColor('#f5f5f5')]),
    ]))
    story.append(ki_table)

    story.append(Paragraph(
        'Die Prüf-KI sollte ein <b>anderes Modell</b> sein als die Erzeuger-KI. '
        'Auch bei nur einem Text: nicht dasselbe Modell prüfen lassen, das ihn erzeugt hat. '
        'Grund: Self-Preference Bias <i>(Panickssery et al., NeurIPS 2024)</i>.',
        BODY_SMALL))

    story.append(Spacer(1, 2*mm))
    story.append(Paragraph(
        'Ref: MV1_node_b.md v1.1.0 + MV2_skalpell.md v1.1.0 | '
        'Validiert: 808 Konv. / 44.121 Nachrichten | github.com/JaKo-OdyC/odyc-monorepo', REF))

    # ========== SEITE 2 ==========
    story.append(PageBreak())

    story.append(Paragraph('SCHRITT 2 — Diagnoseauftrag geben', H2))
    story.append(Paragraph(
        'Diesen Prompt <b>nach</b> der Bestätigung eingeben. Aufgabe auswählen, Gegenstand einsetzen. '
        'Am Ende fragt die KI, ob ein Übergabeprotokoll erstellt werden soll.', BODY))

    # Prompt 2 (links) + QR (rechts) — QR größer wegen dichterem Code
    prompt2_html = prompt2_text.replace('\n', '<br/>')
    qr_p2_img = Image(qr_prompt2_path, width=QR_PROMPT2, height=QR_PROMPT2)

    prompt2_col_w = W - QR_PROMPT2 - 4*mm
    qr2_col_w = QR_PROMPT2 + 4*mm

    p2_data = [[Paragraph(prompt2_html, MONO), qr_p2_img]]
    p2_table = Table(p2_data, colWidths=[prompt2_col_w, qr2_col_w])
    p2_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (0, 0), 'TOP'),
        ('VALIGN', (1, 0), (1, 0), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
        ('BACKGROUND', (0, 0), (0, 0), ACCENT),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (0, 0), 0),
        ('RIGHTPADDING', (0, 0), (0, 0), 0),
        ('LEFTPADDING', (1, 0), (1, 0), 3*mm),
        ('RIGHTPADDING', (1, 0), (1, 0), 0),
    ]))
    story.append(Spacer(1, 1.5*mm))
    story.append(p2_table)
    story.append(Spacer(1, 1.5*mm))

    # --- Übergabeprotokoll ---
    story.append(Paragraph('ÜBERGABEPROTOKOLL — Was ist das?', H2))
    story.append(Paragraph(
        'Ein <b>Container</b> für ein neues Fenster oder eine andere KI. '
        'Enthält die <b>Originaltexte unverändert</b> + Befunde + offene Entscheidungsstellen. '
        'Keine Zusammenfassung, kein Merge. Erst im neuen Fenster wird entschieden und weitergearbeitet.',
        INFO))

    # --- Vier Aufgabentypen ---
    story.append(Paragraph('VIER AUFGABENTYPEN — Beispiele', H2))
    tl = ParagraphStyle('TL', fontSize=7.5, fontName=FONT_B, leading=9.5, textColor=black)
    tr = ParagraphStyle('TR', fontSize=7.5, fontName=FONT, leading=9.5, textColor=black)
    typ_data = [
        [Paragraph('Prüfen<br/>(1 Quelle)', tl),
         Paragraph('Gegenstand: Ein Schüleraufsatz zum Thema "Nachhaltigkeit in der Logistik".<br/>'
                   'Aufgabe: Prüfen — Was ist auffällig, unklar oder problematisch?', tr)],
        [Paragraph('Unterschiede<br/>zeigen<br/>(2 Quellen)', tl),
         Paragraph('Gegenstand: Zwei Erklärungen zum Thema "Kommissionierung"<br/>'
                   '(A von ChatGPT, B von Claude). Aufgabe: Unterschiede zeigen.', tr)],
        [Paragraph('Lücken finden<br/>(2 Quellen<br/>+ Referenz)', tl),
         Paragraph('Gegenstand: Zwei KI-Feedbacks zu einem Schüleraufsatz.<br/>'
                   'Referenz: Lehrplan LF6. Aufgabe: Lücken finden — Was fehlt gegenüber dem Lehrplan?', tr)],
        [Paragraph('Nebeneinander<br/>stellen<br/>(n Quellen)', tl),
         Paragraph('Gegenstand: Drei Definitionen von "Logistikkette"<br/>'
                   '(ChatGPT, Claude, Gemini). Aufgabe: Wo definieren sie unterschiedlich?', tr)],
    ]
    typ_table = Table(typ_data, colWidths=[W*0.20, W*0.80])
    typ_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 2),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ('GRID', (0, 0), (-1, -1), 0.4, GREY),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [white, HexColor('#f5f5f5')]),
    ]))
    story.append(typ_table)

    story.append(Paragraph(
        'Das Prinzip ist immer gleich: Prüfmodus + Diagnoseauftrag + Übergabeprotokoll. '
        'Nur die Anzahl der Quellen variiert.', INFO))
    story.append(Paragraph('"Die KI prüft. Sie entscheidet nicht. Das tun Sie."', QUOTE))

    # --- Ampel ---
    story.append(Paragraph('AMPEL — Wann tiefer prüfen?', H2))
    story.append(Paragraph('Nach jedem Diagnoseauftrag: Ergebnis einordnen.', BODY))
    story.append(Spacer(1, 1*mm))

    ag = ParagraphStyle('AG', fontSize=8, fontName=FONT_B, textColor=GREEN, alignment=TA_CENTER)
    ay = ParagraphStyle('AY', fontSize=8, fontName=FONT_B, textColor=YELLOW, alignment=TA_CENTER)
    ar = ParagraphStyle('AR', fontSize=8, fontName=FONT_B, textColor=RED, alignment=TA_CENTER)
    ac = ParagraphStyle('AC', fontSize=7.5, fontName=FONT, leading=9.5)
    aa = ParagraphStyle('AA', fontSize=7.5, fontName=FONT_B)

    ampel_data = [
        [Paragraph('GRÜN', ag), Paragraph('GELB', ay), Paragraph('ROT', ar)],
        [Paragraph('Max. 1 Befund<br/>Niedrige Sicherheit<br/>Kein Kernproblem', ac),
         Paragraph('2 Befunde<br/>Mittlere Tragweite<br/>Leichte Spannung', ac),
         Paragraph('Sichere Fehler<br/>Kernwiderspruch<br/>Eigenes Zögern', ac)],
        [Paragraph('Entscheiden. Fertig.', aa),
         Paragraph('Optional: tiefer prüfen.', aa),
         Paragraph('Volle Prüfung (MV2).', aa)],
    ]
    cw = W / 3
    ampel_table = Table(ampel_data, colWidths=[cw, cw, cw])
    ampel_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), LIGHT_GREEN),
        ('BACKGROUND', (1, 0), (1, -1), LIGHT_YELLOW),
        ('BACKGROUND', (2, 0), (2, -1), LIGHT_RED),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 3),
        ('BOX', (0, 0), (0, -1), 1.2, GREEN),
        ('BOX', (1, 0), (1, -1), 1.2, YELLOW),
        ('BOX', (2, 0), (2, -1), 1.2, RED),
    ]))
    story.append(ampel_table)

    story.append(Paragraph(
        '"Wenn du bei einem Befund zögerst oder unsicher bist: nicht übergehen, sondern eine Stufe höher prüfen."',
        QUOTE))

    # --- Footer mit PWA-QR ---
    story.append(Spacer(1, 2*mm))
    story.append(HRFlowable(width='100%', thickness=0.5, color=GREY))
    story.append(Spacer(1, 1*mm))

    qr_pwa_img = Image(qr_pwa_path, width=20*mm, height=20*mm)
    ref_text = (
        'Vollständige Referenz: MV1_node_b.md v1.1.0 + MV2_skalpell.md v1.1.0<br/>'
        'QUICK_VALIDATION.md v1.0.0 | Karte v1.4.0<br/>'
        'Repository: github.com/JaKo-OdyC/odyc-monorepo<br/>'
        'Validiert gegen 808 Konversationen / 44.121 Nachrichten<br/>'
        'Corpus-Analyse 2026-02-17'
    )
    ql = ParagraphStyle('QL', fontSize=6.5, fontName=FONT_B, leading=8, textColor=ACCENT, alignment=TA_CENTER)
    qu = ParagraphStyle('QU', fontSize=5.5, fontName=FONT, leading=7, textColor=GREY, alignment=TA_CENTER)

    pwa_qr_w = 24*mm
    footer_data = [
        [Paragraph(ref_text, REF), qr_pwa_img],
        ['', Paragraph('Karte als PWA', ql)],
    ]
    footer_table = Table(footer_data, colWidths=[W - pwa_qr_w, pwa_qr_w])
    footer_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
        ('SPAN', (0, 0), (0, 1)),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(footer_table)

    # Build
    doc.build(story)

    # Cleanup temp QR files
    for f in ['_qr_header.png', '_qr_prompt1.png', '_qr_prompt2.png', '_qr_pwa.png']:
        p = os.path.join(out_dir, f)
        if os.path.exists(p):
            os.remove(p)

    print(f"PDF erstellt: {output_path}")
    print(f"Größe: {output_path.stat().st_size / 1024:.1f} KB")


if __name__ == '__main__':
    output = Path(__file__).parent / 'Pruefmodus_Karte_v1.4.0.pdf'
    build_pdf(output)
