# Deploy Diet PDF Studio to the Cloud (Free)

Access your tool from **any phone, anywhere** — no same Wi-Fi needed.

## Option A: Render.com (Recommended — Free)

1. **Push to GitHub**
   ```bash
   cd diet-pdf-generator
   git init
   git add .
   git commit -m "Diet PDF Studio"
   # Create a repo on github.com, then:
   git remote add origin https://github.com/YOUR_USERNAME/diet-pdf-studio.git
   git push -u origin main
   ```

2. **Deploy on Render**
   - Go to [render.com](https://render.com) → Sign up (free)
   - Click **New +** → **Blueprint**
   - Connect your GitHub repo
   - Render reads `render.yaml` automatically
   - Click **Apply** — deploy takes ~3 minutes

3. **Your live URL**
   - `https://diet-pdf-studio.onrender.com` (or similar)
   - Open on any phone → Add to Home Screen

> Free tier sleeps after 15 min idle. First load may take ~30 seconds.

## Option B: Railway

1. Push to GitHub (same as above)
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Railway auto-detects the Dockerfile
4. Set port to `10000` if prompted

## Option C: Docker (Any VPS)

```bash
docker build -t diet-pdf-studio .
docker run -p 10000:10000 diet-pdf-studio
```

## Excel Workflow

1. Download **Excel template** from the app menu (☰)
2. Fill in client info, macros, and meals in Excel
3. On phone: tap **Excel → PDF (one step)** and upload your file
4. PDF downloads instantly — share with client

### Excel sheets

| Sheet | Purpose |
|-------|---------|
| **Client Info** | Brand, client name, macros, disclaimer |
| **Meal Plan** | All meals and food items |
| **Guidelines** | Guidelines and supplements |

### CLI (desktop)

```bash
./run.sh --create-sample data/sample_client.xlsx
./run.sh data/sample_client.xlsx
./run.sh data/ --batch
```