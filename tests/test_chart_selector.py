from app.viz.chart_selector import choose_chart
def test_time_is_line(): assert choose_chart([{"month":"2025-01","revenue":2}], ["month","revenue"])["type"] == "line"
def test_single_is_metric(): assert choose_chart([{"revenue":2}], ["revenue"])["type"] == "metric"
def test_category_is_pie(): assert choose_chart([{"category":"a","value":2}], ["category","value"])["type"] == "pie"
