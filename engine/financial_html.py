
def write_financial_dashboard(path, idea, data):
    with open(path, "w") as f:
        f.write(f"""
<!doctype html>
<html>
<head>
<meta charset="utf-8"/>
<title>Financial Dashboard - {idea}</title>
<style>
body{{font-family:Arial;margin:20px;}}
.card{{border:1px solid #ddd;padding:15px;border-radius:10px;margin-bottom:15px;}}
</style>
</head>
<body>
<h1>{idea} Financial Dashboard</h1>
<div class="card">
<pre>{data}</pre>
</div>
</body>
</html>
""")
