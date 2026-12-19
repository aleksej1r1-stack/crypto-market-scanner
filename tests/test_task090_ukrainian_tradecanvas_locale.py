from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENTRY = (ROOT / "src/tradecanvas-entry.js").read_text(encoding="utf-8")
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class Task090UkrainianTradeCanvasLocaleTests(unittest.TestCase):
    def test_requested_chart_settings_tabs_are_ukrainian(self):
        expected = {
            "'settings.tab.symbol':'Символ'",
            "'settings.tab.statusLine':'Рядок стану'",
            "'settings.tab.scales':'Шкали'",
            "'settings.tab.appearance':'Вигляд'",
            "'settings.tab.layers':'Шари'",
            "'settings.tab.trading':'Торгівля'",
            "'toolbar.settings':'Налаштування графіка'",
        }
        for item in expected:
            with self.subTest(item=item):
                self.assertIn(item, ENTRY)

    def test_drawing_tools_and_groups_are_ukrainian(self):
        expected = (
            "'tool.flag':'Прапорець'",
            "'tool.arrowMark':'Стрілкова позначка'",
            "'tool.icon':'Піктограма'",
            "'tool.signpost':'Вказівник'",
            "'tool.balloon':'Виноска-бульбашка'",
            "'tool.anchoredText':'Закріплений текст'",
            "'tool.anchoredNote':'Закріплена нотатка'",
            "'tool.note':'Нотатка'",
            "'toolGroup.fibonacci':'Фібоначчі'",
            "'toolGroup.patterns':'Моделі'",
            "'toolGroup.forecasting':'Прогнозування'",
            "'toolGroup.shapes':'Фігури'",
            "'drawing.cursor':'Курсор'",
        )
        for item in expected:
            with self.subTest(item=item):
                self.assertIn(item, ENTRY)

    def test_chart_drawing_and_settings_menus_have_ukrainian_labels(self):
        for key in ("drawingMenu.label", "drawingMenu.settings", "chartMenu.label",
                    "chartMenu.settings", "drawingSettings.tab.text",
                    "drawingSettings.tab.visibility", "drawingOption.showPrice",
                    "drawingOption.showTime"):
            with self.subTest(key=key):
                self.assertRegex(ENTRY, re.escape("'" + key + "'") + r"\s*:\s*'[^']*[А-Яа-яІіЇїЄєҐґ]")

    def test_chart_loading_history_and_server_status_are_ukrainian(self):
        for item in (
            "'status.loading':'Завантаження графіка…'",
            "'history.loading':'Завантаження історії свічок…'",
            "'history.failed':'Не вдалося завантажити старіші свічки'",
        ):
            self.assertIn(item, ENTRY)
        self.assertNotIn("SERVER CALCULATED", HTML)
        self.assertNotIn("Closed-candle signals", HTML)
        self.assertEqual(HTML.count("РОЗРАХОВАНО НА СЕРВЕРІ"), 3)
        self.assertIn("Сигнали за закритими свічками", HTML)

    def test_fear_and_greed_classification_is_translated_without_changing_source_data(self):
        self.assertIn("translateFearGreedClass(fg.classification)", HTML)
        for label in ("Extreme Fear", "Fear", "Neutral", "Greed", "Extreme Greed"):
            self.assertIn("'" + label + "'", HTML)
        self.assertIn("'Extreme Fear':'Надзвичайний страх'", HTML)

    def test_strategy_names_and_binance_strategy_inputs_are_untouched(self):
        for label in ("<strong>Medium-term</strong>", "<strong>Swing</strong>",
                      "<strong>Scalping</strong>"):
            self.assertIn(label, HTML)
        self.assertIn("symbol:coin+'USDT'", HTML)
        self.assertIn("latestRaw.map(row=>({time:Number(row[0]),open:Number(row[1]),high:Number(row[2]),low:Number(row[3]),close:Number(row[4]),volume:Number(row[5])||0}))", HTML)


if __name__ == "__main__":
    unittest.main()
