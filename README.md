# Maphaqa Tender Radar (Free GitHub Setup)

This small package automatically checks South Africa's official **National Treasury eTenders OCDS API** (`https://ocds-api.etenders.gov.za`) every morning at **06:00 SAST** and publishes matching tenders to a free **GitHub Pages** website and JSON feed.

## Pre-configured for Maphaqa Civils and Construction (Pty) Ltd
- **Keywords:** road maintenance, pothole patching, stormwater, bridge works, building maintenance, civil works, culvert, drainage, kerbing, paving, resurfacing, grading, blading, fencing, renovation, roofing, plastering, painting
- **Provinces:** Eastern Cape, Northern Cape, Free State
- **Priority Buyers:** SANRAL, Transnet, Eskom, Inxuba Yethemba Municipality, Chris Hani District Municipality
- **CIDB Highlights:** `1CE` / `CE1` and `1GB` / `GB1` (tenders that don't mention a CIDB grade in the API summary are still kept so nothing gets missed)

---

## Step-by-Step Setup (about 10 minutes, free)

### 1. Create a free GitHub repository
1. Go to [github.com](https://github.com) and sign in (or create a free account).
2. Click **New** (top left) to create a repository.
3. Name it `maphaqa-tenders`, leave it **Public** (required for free GitHub Pages), and click **Create repository**.

### 2. Upload these files
Extract `maphaqa-tenders-github.zip` on your computer. In your new GitHub repository:
1. Click **uploading an existing file**.
2. Drag all files and folders (`config.json`, `fetch_tenders.py`, `README.md`, `docs/`, and `.github/`) into the upload area.
   * **Note:** `.github` is a hidden folder on some computers—if dragging doesn't include `.github/workflows/update-tenders.yml`, click **Add file → Create new file**, type `.github/workflows/update-tenders.yml` as the filename, and paste the file contents.
3. Click **Commit changes**.

### 3. Allow the daily robot to save updates
1. Open **Settings → Actions → General** in your repository.
2. Under **Workflow permissions**, select **Read and write permissions**.
3. Click **Save**.

### 4. Turn on free hosting (GitHub Pages)
1. Open **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
3. Set **Branch** to `main`, folder to **`/docs`**, and click **Save**.
4. After 1–2 minutes, GitHub will show your live link:
   `https://<your-github-username>.github.io/maphaqa-tenders/`

### 5. Run the first tender scan right now
1. Open the **Actions** tab.
2. Click **Update Maphaqa Tenders Daily** on the left.
3. Click **Run workflow → Run workflow**.
4. After about 30–60 seconds, refresh your live GitHub Pages link on your phone to see matching tenders. From then on, it updates automatically every morning at **06:00 SAST**.

---

## Customising later
- Edit **`config.json`** right inside GitHub (pencil icon) to add or remove keywords, provinces, buyers, or CIDB grades.
- Use the **Copy Feed URL** button on your Tender Radar page to get the exact `tenders.json` link if you want to connect it to your Maphaqa POS app later.

## Important note on municipal & SOE coverage
National Treasury's eTenders API does not include every tender posted by municipalities or SOEs. Your Tender Radar page includes one-tap links at the top to **SANRAL**, **SANRAL eSDD**, **Transnet**, **Eskom**, **Inxuba Yethemba**, and **Chris Hani DM** so you can check them in seconds too.
