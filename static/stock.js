// Corporate stock photos, for comedy. Purely decorative (aria-hidden, alt=""),
// so the password flow reads the same with or without them.
// Photos: Unsplash (free license), loaded from their CDN; if offline they hide.
(() => {
  const img = (id, w, h) =>
    `https://images.unsplash.com/photo-${id}?w=${w}&h=${h}&fit=crop&crop=faces&q=70&auto=format`;

  const SITE = [
    "1776597172706-08d4ef926a56", "1773844389459-110d2b5e18e2", "1742844019488-12a9356a7ace",
    "1749025526602-2172d2c9d3be", "1621905252507-b35492cc74b4", "1672748341520-6a839e6c05bb",
    "1581092570490-cc40829efaae",
  ];
  const OFFICE = [
    "1572021335469-31706a17aaef", "1576267423048-15c0040fec78", "1758691737387-a89bb8adf768",
    "1791317771424-82cf79f51fb3", "1758873268113-326c61b29968",
  ];
  const CELEBRATE = ["1758691737138-7b9b1884b1db", "1576267423048-15c0040fec78", "1758691737387-a89bb8adf768"];

  const CAPTIONS = [
    "Dave from Facilities just heard you picked a passphrase.",
    "Our team, moments after you hit 12 characters.",
    "Synergy.",
    "We value your password. We value you.",
    "Linda in Compliance has never been happier.",
    "Proudly not making you change it every 90 days. NIST said so.",
    "Hard hats on. Weak passwords off.",
    "Building a culture of entropy.",
    "This is what 4 random words feels like.",
    "Your security is our #1 priority. Smiling is #2.",
    "Nobody here has ever used Password123.",
  ];
  const CHEERS = [
    "The entire IT department, celebrating your new password.",
    "Leadership has been notified. They are thrilled.",
    "Somewhere, a firewall shed a single tear of joy.",
  ];

  const shuffle = (a) => {
    a = a.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [a[i], a[j]] = [a[j], a[i]];
    }
    return a;
  };
  const pick = (a) => a[Math.floor(Math.random() * a.length)];

  function figure(id, w, h, caption) {
    const f = document.createElement("figure");
    f.className = "stock-photo";
    const i = new Image();
    i.src = img(id, w, h); i.alt = ""; i.loading = "lazy"; i.width = w; i.height = h;
    i.onerror = () => f.remove();
    const c = document.createElement("figcaption");
    c.textContent = caption;
    f.append(i, c);
    return f;
  }

  // Strip: always one job site and one office, then one more from either.
  const site = shuffle(SITE), office = shuffle(OFFICE);
  const third = pick([site[1], office[1]]);
  const photos = shuffle([site[0], office[0], third]);
  const captions = shuffle(CAPTIONS);
  const strip = document.getElementById("stock");
  // Job-site photos get the same deadpan caption every time.
  photos.forEach((id, n) =>
    strip.append(figure(id, 400, 300, SITE.includes(id) ? "*corporate stock photo*" : captions[n])));

  document.getElementById("stockHero").append(figure(pick(CELEBRATE), 800, 450, pick(CHEERS)));
})();
