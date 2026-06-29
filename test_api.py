import requests

url = "http://127.0.0.1:8000/api/predict-food"
img_path = r"D:\EatWise.AI\Image_sample\satay.jpg"

with open(img_path, "rb") as f:
    response = requests.post(url, files={"file": f})

data = response.json()
for p in data["predictions"]:
    print(f"{p['label']:20s} {p['score']}%  ~{p['calories']} kcal")
    print(f"  Tip: {p['hypertension_tip']}\n")