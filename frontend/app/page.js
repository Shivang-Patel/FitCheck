"use client";

import { useState, useEffect, useRef } from "react";
import ReactMarkdown from "react-markdown";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

// ─── Sidebar Navigation ──────────────────────────────────
function Sidebar({ activeTab, setActiveTab }) {
  const navItems = [
    { id: "wardrobe", icon: "👔", label: "My Wardrobe" },
    { id: "upload", icon: "📸", label: "Add Clothing" },
    { id: "recommend", icon: "✨", label: "Get Outfit" },
    { id: "trends", icon: "🔥", label: "Trends & Deals" },
    { id: "declutter", icon: "🧹", label: "Declutter" },
    { id: "chat", icon: "💬", label: "Ask Stylist" },
    { id: "profile", icon: "👤", label: "My Profile" },
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="logo-icon">👗</div>
        <h1>FitCheck</h1>
      </div>
      <nav className="sidebar-nav">
        {navItems.map((item) => (
          <button
            key={item.id}
            className={`nav-item ${activeTab === item.id ? "active" : ""}`}
            onClick={() => setActiveTab(item.id)}
          >
            <span className="nav-icon">{item.icon}</span>
            {item.label}
          </button>
        ))}
      </nav>
      <div style={{ borderTop: "1px solid var(--border-subtle)", paddingTop: 16, marginTop: "auto" }}>
        <div style={{ fontSize: 12, color: "var(--text-muted)", padding: "0 16px" }}>
          Powered by Reka · Tavily · Yutori
        </div>
      </div>
    </aside>
  );
}

// ─── Wardrobe Page ────────────────────────────────────────
function WardrobePage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchWardrobe();
  }, []);

  const fetchWardrobe = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/wardrobe`);
      const data = await res.json();
      setItems(data.items || []);
    } catch (e) {
      console.error("Failed to fetch wardrobe:", e);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await fetch(`${API_BASE}/api/wardrobe/${id}`, { method: "DELETE" });
      setItems(items.filter((i) => i.id !== id));
    } catch (e) {
      console.error("Failed to delete item:", e);
    }
  };

  return (
    <>
      <div className="page-header">
        <h2>My Wardrobe</h2>
        <p>Your digital closet — all your clothing items at a glance</p>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-icon violet">👔</div>
          <div>
            <div className="stat-value">{items.length}</div>
            <div className="stat-label">Total Items</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon pink">🎨</div>
          <div>
            <div className="stat-value">{[...new Set(items.map((i) => i.category))].length}</div>
            <div className="stat-label">Categories</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon emerald">🌿</div>
          <div>
            <div className="stat-value">{[...new Set(items.map((i) => i.style))].length}</div>
            <div className="stat-label">Styles</div>
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-icon amber">⚡</div>
          <div>
            <div className="stat-value">{items.filter((i) => i.condition === "new" || i.condition === "good").length}</div>
            <div className="stat-label">Great Condition</div>
          </div>
        </div>
      </div>

      {loading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: 60 }}>
          <div className="loading-spinner" />
        </div>
      ) : items.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">👗</div>
          <h3>Your wardrobe is empty</h3>
          <p>Start by uploading photos of your clothing items</p>
        </div>
      ) : (
        <div className="wardrobe-grid">
          {items.map((item) => (
            <div key={item.id} className="clothing-card">
              {item.image_url ? (
                <img src={item.image_url} className="card-image" alt={item.category} />
              ) : (
                <div className="card-image" style={{ display: "flex", alignItems: "center", justifyContent: "center", fontSize: 48 }}>
                  {item.category === "shoes" || item.category === "sneakers" || item.category === "boots" ? "👟" :
                    item.category === "pants" || item.category === "jeans" ? "👖" :
                      item.category === "dress" ? "👗" :
                        item.category === "jacket" || item.category === "coat" || item.category === "blazer" ? "🧥" :
                          item.category === "hat" ? "🧢" :
                            item.category === "bag" ? "👜" : "👕"}
                </div>
              )}
              <div className="card-body">
                <div className="card-title">{item.color} {item.category}</div>
                <div className="card-tags">
                  <span className="tag style">{item.style}</span>
                  <span className="tag season">{item.season}</span>
                  <span className="tag formality">{item.formality}</span>
                  {item.material && <span className="tag material">{item.material}</span>}
                  {item.pattern && <span className="tag pattern">{item.pattern}</span>}
                </div>
                <button
                  onClick={() => handleDelete(item.id)}
                  style={{
                    marginTop: 10, padding: "4px 10px", fontSize: 11,
                    background: "rgba(248,113,113,0.1)", color: "var(--accent-danger)",
                    border: "1px solid rgba(248,113,113,0.2)", borderRadius: "var(--radius-full)",
                    cursor: "pointer"
                  }}
                >
                  Remove
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}

// ─── Upload Page ──────────────────────────────────────────
function UploadPage({ onUploaded }) {
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState(null);
  const fileRef = useRef(null);

  const handleFiles = async (files) => {
    if (!files || files.length === 0) return;
    setUploading(true);
    setResult(null);

    const formData = new FormData();
    Array.from(files).forEach(file => {
      formData.append("files", file);
    });

    try {
      const res = await fetch(`${API_BASE}/api/wardrobe/upload`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      setResult(data);
      if (onUploaded) onUploaded();
    } catch (e) {
      setResult({ success: false, error: e.message });
    } finally {
      setUploading(false);
    }
  };

  return (
    <>
      <div className="page-header">
        <h2>Add Clothing</h2>
        <p>Upload a photo and our AI will automatically identify and categorize it</p>
      </div>

      <div
        className={`upload-zone ${dragging ? "dragging" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); handleFiles(e.dataTransfer.files); }}
        onClick={() => fileRef.current?.click()}
      >
        <input
          ref={fileRef}
          type="file"
          accept="image/*"
          multiple
          style={{ display: "none" }}
          onChange={(e) => handleFiles(e.target.files)}
        />
        {uploading ? (
          <>
            <div className="loading-spinner" style={{ margin: "0 auto 16px" }} />
            <h3>Analyzing your clothing...</h3>
            <p>Our AI is identifying category, color, style, and more</p>
          </>
        ) : (
          <>
            <div className="upload-icon">📸</div>
            <h3>Drop your clothing photo here</h3>
            <p>or click to browse — supports JPG, PNG, WEBP</p>
          </>
        )}
      </div>

      {result && (
        <div style={{ marginTop: 24 }}>
          <h3 style={{ marginBottom: 16, fontFamily: "var(--font-display)", textAlign: "center" }}>
            {result.success ? "✅ Successfully Uploaded!" : "❌ Upload Failed"}
          </h3>
          {result.results && result.results.map((resData, index) => (
            <div key={index} className="card" style={{ marginBottom: 16 }}>
              {resData.analysis && (
                <>
                  <h4 style={{ marginBottom: 16 }}>Item {index + 1}</h4>
                  <div style={{ display: "flex", gap: 16, marginBottom: 16 }}>
                    {resData.item?.image_url && (
                      <img src={resData.item.image_url} style={{ width: 100, height: 100, objectFit: "cover", borderRadius: "12px", border: "1px solid var(--border-subtle)" }} alt="Item" />
                    )}
                    <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))", gap: 12, flex: 1 }}>
                      {Object.entries(resData.analysis).filter(([k]) => k !== "description").map(([key, value]) => (
                        <div key={key} style={{ padding: 12, background: "var(--bg-secondary)", borderRadius: "var(--radius-md)" }}>
                          <div style={{ fontSize: 11, color: "var(--text-muted)", textTransform: "uppercase", marginBottom: 4 }}>{key}</div>
                          <div style={{ fontSize: 14, fontWeight: 500 }}>{value || "—"}</div>
                        </div>
                      ))}
                    </div>
                  </div>
                  {resData.analysis.description && (
                    <p style={{ marginTop: 16, color: "var(--text-secondary)", fontStyle: "italic" }}>
                      {resData.analysis.description}
                    </p>
                  )}
                </>
              )}
            </div>
          ))}
        </div>
      )}
    </>
  );
}

// ─── Recommend Page ───────────────────────────────────────
function RecommendPage() {
  const [citySelection, setCitySelection] = useState("San Francisco");
  const [customCity, setCustomCity] = useState("");
  const [occasionSelection, setOccasionSelection] = useState("casual day out");
  const [customOccasion, setCustomOccasion] = useState("");
  const [preferences, setPreferences] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const handleRecommend = async () => {
    setLoading(true);
    try {
      const finalCity = citySelection === "Other" ? customCity : citySelection;
      const finalOccasion = occasionSelection === "Other" ? customOccasion : occasionSelection;

      if (!finalCity || !finalOccasion) {
        alert("Please provide both a city and an occasion.");
        setLoading(false);
        return;
      }

      const res = await fetch(`${API_BASE}/api/recommend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ city: finalCity, occasion: finalOccasion, preferences }),
      });
      const data = await res.json();
      setResult(data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <div className="page-header">
        <h2>Get Outfit Recommendation</h2>
        <p>Tell us where you're going and we'll pick the perfect outfit from your wardrobe</p>
      </div>

      <div className="card" style={{ marginBottom: 24 }}>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
          <div className="form-group">
            <label>Your City</label>
            <select className="form-input" style={{ appearance: "auto" }} value={citySelection} onChange={(e) => setCitySelection(e.target.value)}>
              <option value="San Francisco">San Francisco</option>
              <option value="New York">New York</option>
              <option value="London">London</option>
              <option value="Tokyo">Tokyo</option>
              <option value="Paris">Paris</option>
              <option value="Other">Other...</option>
            </select>
            {citySelection === "Other" && (
              <input
                className="form-input"
                style={{ marginTop: 10 }}
                value={customCity}
                onChange={(e) => setCustomCity(e.target.value)}
                placeholder="Enter your city..."
              />
            )}
          </div>
          <div className="form-group">
            <label>Occasion</label>
            <select className="form-input" style={{ appearance: "auto" }} value={occasionSelection} onChange={(e) => setOccasionSelection(e.target.value)}>
              <option value="casual day out">Casual Day Out</option>
              <option value="office workday">Office / Workday</option>
              <option value="dinner date">Dinner Date</option>
              <option value="night out">Night Out / Clubbing</option>
              <option value="gym workout">Gym / Workout</option>
              <option value="formal event">Formal Event / Wedding</option>
              <option value="Other">Other...</option>
            </select>
            {occasionSelection === "Other" && (
              <input
                className="form-input"
                style={{ marginTop: 10 }}
                value={customOccasion}
                onChange={(e) => setCustomOccasion(e.target.value)}
                placeholder="Enter specific occasion..."
              />
            )}
          </div>
        </div>
        <div className="form-group">
          <label>Preferences (optional)</label>
          <input className="form-input" value={preferences} onChange={(e) => setPreferences(e.target.value)} placeholder="e.g. I want something colorful, no heels" />
        </div>
        <button className="btn btn-primary btn-lg" onClick={handleRecommend} disabled={loading}>
          {loading ? <><div className="loading-spinner" style={{ width: 18, height: 18 }} /> Thinking...</> : "✨ Get Outfit Recommendation"}
        </button>
      </div>

      {result && (
        <>
          {result.weather && (
            <div className="weather-card">
              <div className="weather-temp">{result.weather.temperature_f}°F</div>
              <div className="weather-desc">{result.weather.city} — {result.weather.description}</div>
            </div>
          )}
          <div className="recommendation-panel">
            <h3>🎨 Your Outfit Recommendation</h3>

            {result.selected_items && result.selected_items.length > 0 && (
              <div style={{ marginBottom: 20 }}>
                <h4 style={{ marginBottom: 12, fontSize: "14px", color: "var(--text-secondary)" }}>Items Selected from Your Wardrobe:</h4>
                <div style={{ display: "flex", gap: 12, overflowX: "auto", paddingBottom: 8 }}>
                  {result.selected_items.map((item, idx) => (
                    <div key={idx} style={{
                      flexShrink: 0,
                      width: 100,
                      background: "var(--bg-secondary)",
                      borderRadius: "var(--radius-md)",
                      overflow: "hidden",
                      border: "1px solid var(--border-subtle)"
                    }}>
                      {item.image_url ? (
                        <img src={item.image_url} alt={item.category} style={{ width: "100%", height: 100, objectFit: "cover" }} />
                      ) : (
                        <div style={{ width: "100%", height: 100, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 32 }}>
                          👕
                        </div>
                      )}
                      <div style={{ padding: 8, fontSize: 11, textAlign: "center", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
                        {item.color} {item.category}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <ReactMarkdown>{result.recommendation}</ReactMarkdown>
          </div>
          {result.image_url && (
            <div className="recommendation-panel" style={{ marginTop: 16, textAlign: 'center' }}>
              <h3 style={{ marginBottom: 16 }}>👀 How You'll Look</h3>
              <img
                src={result.image_url}
                alt="Outfit Visualization"
                style={{
                  maxWidth: '100%',
                  maxHeight: '600px',
                  borderRadius: 'var(--radius-lg)',
                  boxShadow: '0 10px 30px rgba(0,0,0,0.3)',
                  objectFit: 'cover'
                }}
              />
            </div>
          )}
        </>
      )}
    </>
  );
}

// ─── Trends Page ──────────────────────────────────────────
function TrendsPage() {
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [dealsQuery, setDealsQuery] = useState("");
  const [budget, setBudget] = useState("");
  const [deals, setDeals] = useState(null);
  const [dealsLoading, setDealsLoading] = useState(false);
  const [tab, setTab] = useState("trends");

  const searchTrends = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/trends`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: query || null }),
      });
      setResults(await res.json());
    } catch (e) { console.error(e); } finally { setLoading(false); }
  };

  const searchDeals = async () => {
    setDealsLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/deals`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ occasion: dealsQuery, budget: budget ? parseFloat(budget) : null }),
      });
      setDeals(await res.json());
    } catch (e) { console.error(e); } finally { setDealsLoading(false); }
  };

  return (
    <>
      <div className="page-header">
        <h2>Trends & Deals</h2>
        <p>Stay ahead of fashion trends and find the best deals</p>
      </div>

      <div className="section-tabs">
        <button className={`section-tab ${tab === "trends" ? "active" : ""}`} onClick={() => setTab("trends")}>🔥 Trends</button>
        <button className={`section-tab ${tab === "deals" ? "active" : ""}`} onClick={() => setTab("deals")}>💰 Deals</button>
      </div>

      {tab === "trends" && (
        <>
          <div className="card" style={{ marginBottom: 24 }}>
            <div style={{ display: "flex", gap: 12 }}>
              <input className="form-input" value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Search fashion trends... (e.g. spring workwear, streetwear)" style={{ flex: 1 }} />
              <button className="btn btn-primary" onClick={searchTrends} disabled={loading}>
                {loading ? <div className="loading-spinner" style={{ width: 18, height: 18 }} /> : "Search"}
              </button>
            </div>
          </div>
          {results?.tavily?.trends && (
            <>
              <div className="recommendation-panel" style={{ marginBottom: 24 }}>
                <h3>✨ AI Trend Analysis</h3>
                <p style={{ color: "var(--text-secondary)", marginBottom: 24, fontSize: 14 }}>
                  {results.tavily.answer || "We've scoured the web and synthesized the latest articles to bring you these insights:"}
                </p>
                <div className="trend-grid">
                  {results.tavily.trends.map((trend, i) => (
                    <div key={i} className="trend-card">
                      {trend.image_url && (
                        <div className="trend-image-container">
                          <img src={trend.image_url} alt={trend.title} className="trend-image" />
                        </div>
                      )}
                      <div className="trend-content">
                        <h4 className="trend-title">{trend.title}</h4>
                        <p className="trend-description">{trend.description}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 style={{ marginBottom: 16, fontSize: 15, color: "var(--text-secondary)" }}>Original Sources used for this Analysis</h4>
                <div className="source-grid">
                  {results.tavily.results?.map((r, i) => (
                    <div key={i} className="result-card">
                      <h4 style={{ fontSize: 14, marginBottom: 8 }}>{r.title}</h4>
                      <p style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 12, flex: 1 }}>{r.content?.slice(0, 150)}...</p>
                      <a href={r.url} target="_blank" rel="noopener noreferrer">Read Original Article →</a>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </>
      )}

      {tab === "deals" && (
        <>
          <div className="card" style={{ marginBottom: 24 }}>
            <div className="form-group">
              <label className="form-label">What do you need?</label>
              <input
                className="form-input"
                value={dealsQuery}
                onChange={(e) => setDealsQuery(e.target.value)}
                placeholder="e.g. Office wear, summer vacation, business meeting"
              />
            </div>
            <div className="form-group" style={{ marginTop: 16 }}>
              <label className="form-label">Budget: ${budget || 50}</label>
              <input
                className="form-input"
                type="range"
                min="0"
                max="1000"
                step="10"
                value={budget || 50}
                onChange={(e) => setBudget(e.target.value)}
                style={{ height: '32px', cursor: 'pointer' }}
              />
            </div>
            <button className="btn btn-primary" onClick={searchDeals} disabled={dealsLoading} style={{ marginTop: 20 }}>
              {dealsLoading ? <><div className="loading-spinner" style={{ width: 18, height: 18 }} /> Finding deals...</> : "💰 Find Deals"}
            </button>
          </div>

          <div className="deals-container">
            {deals?.recommendations?.map((rec, i) => (
              <div key={i} className="deal-section">
                <div className="deal-item-header">
                  <h3>🛍️ {rec.item}</h3>
                </div>
                {rec.reasoning && (
                  <div className="deal-reasoning">
                    {rec.reasoning}
                  </div>
                )}

                <div className="deal-grid">
                  {rec.deals?.map((deal, j) => (
                    <div key={j} className="deal-card">
                      {deal.image_url ? (
                        <div className="deal-img-wrapper">
                          <img src={deal.image_url} alt={deal.title} className="deal-img" />
                          {j === 0 && <div className="deal-badge">Top Pick</div>}
                        </div>
                      ) : (
                        <div className="deal-img-wrapper">
                          <div style={{ width: "100%", height: "100%", display: "flex", alignItems: "center", justifyContent: "center", background: "var(--bg-tertiary)", fontSize: 32 }}>
                            🛍️
                          </div>
                        </div>
                      )}

                      <div className="deal-info">
                        <div className="deal-title">{deal.title}</div>
                        <div className="deal-excerpt">{deal.content}</div>
                        <a href={deal.url} target="_blank" rel="noopener noreferrer" className="deal-link">
                          View Deal <span style={{ fontSize: 16 }}>→</span>
                        </a>
                      </div>
                    </div>
                  ))}

                  {/* If no specific deals found for this item */}
                  {(!rec.deals || rec.deals.length === 0) && (
                    <div className="card" style={{ gridColumn: "span 3", textAlign: "center", padding: "40px" }}>
                      <p style={{ color: "var(--text-muted)" }}>No specific deals found for this item. Try a different query.</p>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>

          {deals?.recommendations?.length === 0 && !dealsLoading && (
            <div className="empty-state" style={{ marginTop: 40 }}>
              <div className="empty-icon">💸</div>
              <h3>No deals found yet</h3>
              <p>Enter what you need above to see personalized deals and missing wardrobe pieces.</p>
            </div>
          )}
        </>
      )}
    </>
  );
}

// ─── Declutter Page ───────────────────────────────────────
// ─── Declutter Page ───────────────────────────────────────
function DeclutterPage() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);

  const analyze = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/declutter`, { method: "POST" });
      const data = await res.json();
      if (!data.success) {
        alert(data.error || data.analysis || "Audit failed. Please try again.");
        setResult(null);
      } else {
        setResult(data);
      }
    } catch (e) {
      console.error(e);
      alert("Something went wrong with the audit.");
    } finally { setLoading(false); }
  };

  return (
    <>
      <div className="page-header">
        <h2>Smart Wardrobe Audit</h2>
        <p>Our AI analyzes every piece you own to help you maintain a curated, high-value wardrobe.</p>
      </div>

      <div style={{ marginBottom: 32, textAlign: "center" }}>
        <button className="btn btn-primary btn-lg" onClick={analyze} disabled={loading}>
          {loading ? <><div className="loading-spinner" style={{ width: 18, height: 18 }} /> Auditing wardrobe...</> : "🧹 Start Wardrobe Audit"}
        </button>
      </div>

      {result?.results && (
        <div className="trend-grid">
          {result.results.map((res, i) => (
            <div key={i} className="trend-card" style={{ display: 'flex', flexDirection: 'column' }}>
              {res.item_details?.image_url && (
                <div className="trend-image-container" style={{ height: 200 }}>
                  <img
                    src={res.item_details.image_url}
                    alt={res.item_details.category}
                    className="trend-image"
                    style={{ height: '100%', objectFit: 'cover' }}
                  />
                  <div style={{
                    position: 'absolute', top: 12, right: 12,
                    padding: '4px 12px', borderRadius: 'var(--radius-full)',
                    fontSize: 12, fontWeight: 700, textTransform: 'uppercase',
                    background: res.verdict === 'Sell' ? 'var(--accent-danger)' : 'var(--accent-emerald)',
                    color: 'white', boxShadow: '0 2px 10px rgba(0,0,0,0.3)'
                  }}>
                    {res.verdict}
                  </div>
                </div>
              )}
              <div className="trend-content" style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 8 }}>
                  <h4 className="trend-title" style={{ margin: 0 }}>{res.item_details.color} {res.item_details.category}</h4>
                  {res.estimated_price && (
                    <span style={{ color: 'var(--accent-emerald)', fontWeight: 700, fontSize: 16 }}>
                      ${res.estimated_price}
                    </span>
                  )}
                </div>
                <p className="trend-description" style={{ fontSize: 13, color: 'var(--text-secondary)', marginBottom: 12 }}>
                  {res.analysis}
                </p>
                <div style={{
                  marginTop: 'auto', paddingTop: 12, borderTop: '1px solid var(--border-subtle)',
                  fontSize: 12, color: 'var(--text-muted)', fontStyle: 'italic'
                }}>
                  {res.reasoning}
                </div>
                {res.verdict === 'Sell' && (
                  <a
                    href={`https://poshmark.com/search?query=${encodeURIComponent(res.item_details.color + ' ' + res.item_details.category)}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-secondary btn-sm"
                    style={{ marginTop: 16, width: '100%' }}
                  >
                    Sell on Poshmark →
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {result && result.results && result.results.length === 0 && !loading && (
        <div className="empty-state">
          <div className="empty-icon">📂</div>
          <h3>Your wardrobe is already perfectly curated!</h3>
          <p>No items were suggested for removal at this time.</p>
        </div>
      )}
    </>
  );
}

// ─── Chat Page ────────────────────────────────────────────
function ChatPage() {
  const [messages, setMessages] = useState([
    { role: "assistant", content: "Hey there! 👋 I'm your personal FitCheck stylist. Ask me anything about fashion, outfits, your wardrobe, or styling tips!" },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEnd = useRef(null);

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    if (!input.trim() || loading) return;
    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMsg, city: "" }),
      });
      const data = await res.json();
      setMessages((prev) => [...prev, { role: "assistant", content: data.response }]);
    } catch (e) {
      setMessages((prev) => [...prev, { role: "assistant", content: "Sorry, I had trouble connecting. Please try again!" }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <>
      <div className="page-header">
        <h2>Ask Your Stylist</h2>
        <p>Chat with your AI fashion advisor</p>
      </div>

      <div className="chat-container">
        <div className="chat-messages">
          {messages.map((msg, i) => (
            <div key={i} className={`chat-message ${msg.role} md-chat`}>
              <ReactMarkdown>{msg.content}</ReactMarkdown>
            </div>
          ))}
          {loading && (
            <div className="chat-message assistant loading-pulse">
              Thinking... ✨
            </div>
          )}
          <div ref={messagesEnd} />
        </div>
        <div className="chat-input-area">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && send()}
            placeholder="Ask about outfits, trends, styling tips..."
            disabled={loading}
          />
          <button className="btn btn-primary btn-icon" onClick={send} disabled={loading || !input.trim()}>
            →
          </button>
        </div>
      </div>
    </>
  );
}

// ─── Profile Page ─────────────────────────────────────────
function ProfilePage() {
  const [profile, setProfile] = useState({
    name: "",
    pronouns: "",
    body_type: "",
    personal_style: "",
    sizes: "",
    budget: "",
    gender: "",
  });
  const [images, setImages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [uploadingImage, setUploadingImage] = useState(false);
  const [detecting, setDetecting] = useState(false);
  const [success, setSuccess] = useState(false);
  const fileRef = useRef(null);

  useEffect(() => {
    fetchProfile();
    fetchImages();
  }, []);

  const fetchProfile = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/profile`);
      const data = await res.json();
      setProfile(data);
    } catch (e) { console.error("Failed to fetch profile", e); }
    finally { setLoading(false); }
  };

  const fetchImages = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/profile/images`);
      const data = await res.json();
      setImages(data.images || []);
    } catch (e) { console.error("Failed to fetch images", e); }
  };

  const saveProfile = async () => {
    setSaving(true);
    setSuccess(false);
    try {
      await fetch(`${API_BASE}/api/profile`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(profile),
      });
      setSuccess(true);
      setTimeout(() => setSuccess(false), 3000);
    } catch (e) { console.error("Failed to save profile", e); }
    finally { setSaving(false); }
  };

  const handleImageUpload = async (files) => {
    if (!files || files.length === 0) return;
    setUploadingImage(true);

    const formData = new FormData();
    Array.from(files).forEach((file) => {
      formData.append("files", file);
    });

    try {
      const res = await fetch(`${API_BASE}/api/profile/upload_image`, {
        method: "POST",
        body: formData,
      });
      // Re-fetch images to show the newly uploaded one
      fetchImages();
    } catch (e) {
      console.error("Failed to upload profile image:", e);
    } finally {
      setUploadingImage(false);
    }
  };

  const handleAutoDetect = async () => {
    if (images.length === 0) {
      alert("Please upload at least one photo first.");
      return;
    }
    setDetecting(true);
    try {
      const res = await fetch(`${API_BASE}/api/profile/detect`, {
        method: "POST",
      });
      const data = await res.json();

      if (data.success) {
        setProfile(prev => ({
          ...prev,
          ...(data.body_type && { body_type: data.body_type }),
          ...(data.sizes && { sizes: data.sizes })
        }));
      } else if (data.detail) {
        alert("Detection failed: " + data.detail);
      }
    } catch (e) {
      console.error("Failed to auto-detect:", e);
    } finally {
      setDetecting(false);
    }
  };

  const handleDeleteImage = async (imageId) => {
    try {
      await fetch(`${API_BASE}/api/profile/images/${imageId}`, {
        method: "DELETE",
      });
      fetchImages();
    } catch (e) {
      console.error("Failed to delete image:", e);
    }
  };

  const handleChange = (e) => {
    setProfile({ ...profile, [e.target.name]: e.target.value });
  };

  return (
    <>
      <div className="page-header">
        <h2>My Profile</h2>
        <p>Tell us about yourself to get personalized fashion and outfit recommendations</p>
      </div>

      {loading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: 60 }}>
          <div className="loading-spinner" />
        </div>
      ) : (
        <div className="card" style={{ maxWidth: 600 }}>
          <div className="form-group">
            <label>Name</label>
            <input className="form-input" name="name" value={profile.name || ""} onChange={handleChange} placeholder="e.g. Alex" />
          </div>

          <div className="form-group">
            <label>Gender (for tailored results)</label>
            <select className="form-input" name="gender" value={profile.gender || ""} onChange={handleChange}>
              <option value="">Select gender</option>
              <option value="Men">Men</option>
              <option value="Women">Women</option>
              <option value="Unisex">Unisex</option>
              <option value="Non-binary">Non-binary</option>
            </select>
          </div>

          <div className="form-group">
            <label>Pronouns (Optional)</label>
            <input className="form-input" name="pronouns" value={profile.pronouns || ""} onChange={handleChange} placeholder="e.g. they/them, she/her" />
          </div>

          <div className="form-group">
            <label>Auto-Detect Physical Traits</label>
            <p style={{ fontSize: 13, color: "var(--text-muted)", marginBottom: 12 }}>
              Upload photos of yourself below, then click Auto-Detect to have AI infer your body type and typical clothing sizes.
            </p>
            <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 12 }}>
              <button
                className="btn btn-secondary"
                onClick={() => fileRef.current?.click()}
                disabled={uploadingImage}
                style={{ whiteSpace: "nowrap" }}
              >
                {uploadingImage ? "Uploading..." : "📸 Upload Photo"}
              </button>

              <button
                className="btn btn-primary"
                onClick={handleAutoDetect}
                disabled={detecting || images.length === 0}
                style={{ whiteSpace: "nowrap" }}
              >
                {detecting ? "Analyzing..." : "✨ Auto-Detect"}
              </button>
            </div>

            <input
              ref={fileRef}
              type="file"
              accept="image/*"
              multiple
              style={{ display: "none" }}
              onChange={(e) => handleImageUpload(e.target.files)}
            />

            {images.length > 0 && (
              <div style={{ display: "flex", gap: 12, overflowX: "auto", paddingBottom: 8, marginTop: 8 }}>
                {images.map(img => (
                  <div key={img.id} style={{ position: "relative", flexShrink: 0 }}>
                    <img
                      src={img.url}
                      alt="User photo"
                      style={{
                        width: 80, height: 80, objectFit: "cover",
                        borderRadius: "var(--radius-md)", border: "1px solid var(--border-subtle)"
                      }}
                    />
                    <button
                      onClick={() => handleDeleteImage(img.id)}
                      style={{
                        position: "absolute",
                        top: -6, right: -6,
                        background: "var(--accent-danger)",
                        color: "white",
                        border: "none",
                        borderRadius: "50%",
                        width: 24, height: 24,
                        display: "flex", alignItems: "center", justifyContent: "center",
                        cursor: "pointer",
                        fontSize: 12,
                        boxShadow: "0 2px 4px rgba(0,0,0,0.2)"
                      }}
                      title="Delete photo"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            )}
            <p style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4 }}>
              Uploaded photos will be analyzed together.
            </p>
          </div>

          <div className="form-group">
            <label>Body Type <span style={{ fontSize: 12, color: "var(--text-muted)", fontWeight: "normal", marginLeft: 8 }}>(Auto-filled or manual)</span></label>
            <input className="form-input" name="body_type" value={profile.body_type || ""} onChange={handleChange} placeholder="e.g. Athletic, Curvy, Petite, Tall" />
          </div>

          <div className="form-group">
            <label>Clothing Sizes <span style={{ fontSize: 12, color: "var(--text-muted)", fontWeight: "normal", marginLeft: 8 }}>(Auto-filled or manual)</span></label>
            <input className="form-input" name="sizes" value={profile.sizes || ""} onChange={handleChange} placeholder="e.g. Tops: M, Pants: 32, Shoes: US 10" />
          </div>

          <div className="form-group">
            <label>Personal Style Preferences</label>
            <textarea className="form-input" name="personal_style" value={profile.personal_style || ""} onChange={handleChange} placeholder="e.g. Minimalist, Earth tones, Vintage, Preppy" rows={3} style={{ resize: "vertical" }} />
          </div>

          <div className="form-group">
            <label>Typical Outfit Budget</label>
            <input className="form-input" name="budget" value={profile.budget || ""} onChange={handleChange} placeholder="e.g. $100-$300 or 'Luxury'" />
          </div>

          <div style={{ marginTop: 24, display: "flex", alignItems: "center" }}>
            <button className="btn btn-primary" onClick={saveProfile} disabled={saving}>
              {saving ? "Saving..." : "💾 Save Profile"}
            </button>
            {success && <span style={{ marginLeft: 16, color: "var(--accent-emerald)" }}>✅ Saved successfully!</span>}
          </div>
        </div>
      )}
    </>
  );
}

// ─── Main App ─────────────────────────────────────────────
export default function Home() {
  const [activeTab, setActiveTab] = useState("wardrobe");

  const renderPage = () => {
    switch (activeTab) {
      case "wardrobe": return <WardrobePage />;
      case "upload": return <UploadPage onUploaded={() => setActiveTab("wardrobe")} />;
      case "recommend": return <RecommendPage />;
      case "trends": return <TrendsPage />;
      case "declutter": return <DeclutterPage />;
      case "chat": return <ChatPage />;
      case "profile": return <ProfilePage />;
      default: return <WardrobePage />;
    }
  };

  return (
    <div className="app-layout">
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
      <main className="main-content">
        {renderPage()}
      </main>
    </div>
  );
}
