import { useState, useEffect, createContext, useContext } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Link, useNavigate, useParams, Navigate } from "react-router-dom";
import axios from "axios";
import { Menu, X, ShieldCheck, Truck, Phone, Award, ChevronRight, Package, LogIn, LogOut, Settings, Plus, Trash2, Edit, Search, ArrowLeft, Loader2 } from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Auth Context
const AuthContext = createContext();

const useAuth = () => useContext(AuthContext);

const AuthProvider = ({ children }) => {
  const [token, setToken] = useState(localStorage.getItem('admin_token'));
  const [isAdmin, setIsAdmin] = useState(!!localStorage.getItem('admin_token'));

  const login = (newToken) => {
    localStorage.setItem('admin_token', newToken);
    setToken(newToken);
    setIsAdmin(true);
  };

  const logout = () => {
    localStorage.removeItem('admin_token');
    setToken(null);
    setIsAdmin(false);
  };

  return (
    <AuthContext.Provider value={{ token, isAdmin, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

// API Helper
const apiClient = axios.create({ baseURL: API });

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('admin_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Header Component
const Header = () => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { isAdmin, logout } = useAuth();

  return (
    <header className="bg-white shadow-sm sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          <Link to="/" className="flex items-center gap-2" data-testid="logo-link">
            <ShieldCheck className="h-8 w-8 text-blue-600" />
            <span className="text-xl font-bold text-gray-900">Gürsan Çelik</span>
          </Link>

          <nav className="hidden md:flex items-center gap-6">
            <Link to="/" className="text-gray-600 hover:text-blue-600 transition" data-testid="nav-home">Ana Sayfa</Link>
            <Link to="/celik-dolap" className="text-gray-600 hover:text-blue-600 transition font-medium" data-testid="nav-celik-dolap">Çelik Dolap</Link>
            <Link to="/iletisim" className="text-gray-600 hover:text-blue-600 transition" data-testid="nav-contact">İletişim</Link>
            {isAdmin ? (
              <>
                <Link to="/admin" className="text-blue-600 hover:text-blue-700 transition flex items-center gap-1" data-testid="nav-admin">
                  <Settings className="h-4 w-4" /> Admin
                </Link>
                <button onClick={logout} className="text-red-600 hover:text-red-700 transition flex items-center gap-1" data-testid="logout-btn">
                  <LogOut className="h-4 w-4" /> Çıkış
                </button>
              </>
            ) : (
              <Link to="/admin/login" className="text-gray-600 hover:text-blue-600 transition flex items-center gap-1" data-testid="nav-login">
                <LogIn className="h-4 w-4" /> Giriş
              </Link>
            )}
          </nav>

          <button className="md:hidden" onClick={() => setMobileMenuOpen(!mobileMenuOpen)} data-testid="mobile-menu-btn">
            {mobileMenuOpen ? <X className="h-6 w-6" /> : <Menu className="h-6 w-6" />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div className="md:hidden py-4 border-t">
            <nav className="flex flex-col gap-4">
              <Link to="/" className="text-gray-600 hover:text-blue-600" onClick={() => setMobileMenuOpen(false)}>Ana Sayfa</Link>
              <Link to="/celik-dolap" className="text-gray-600 hover:text-blue-600 font-medium" onClick={() => setMobileMenuOpen(false)}>Çelik Dolap</Link>
              <Link to="/iletisim" className="text-gray-600 hover:text-blue-600" onClick={() => setMobileMenuOpen(false)}>İletişim</Link>
              {isAdmin ? (
                <>
                  <Link to="/admin" className="text-blue-600" onClick={() => setMobileMenuOpen(false)}>Admin Panel</Link>
                  <button onClick={() => { logout(); setMobileMenuOpen(false); }} className="text-red-600 text-left">Çıkış</button>
                </>
              ) : (
                <Link to="/admin/login" className="text-gray-600" onClick={() => setMobileMenuOpen(false)}>Giriş</Link>
              )}
            </nav>
          </div>
        )}
      </div>
    </header>
  );
};

// Footer Component
const Footer = () => (
  <footer className="bg-gray-900 text-white py-12">
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        <div>
          <div className="flex items-center gap-2 mb-4">
            <ShieldCheck className="h-8 w-8 text-blue-400" />
            <span className="text-xl font-bold">Gürsan Çelik</span>
          </div>
          <p className="text-gray-400">Türkiye'nin güvenilir çelik kasa ve çelik dolap tedarikçisi.</p>
        </div>
        <div>
          <h3 className="text-lg font-semibold mb-4">Hızlı Linkler</h3>
          <ul className="space-y-2 text-gray-400">
            <li><Link to="/" className="hover:text-white transition">Ana Sayfa</Link></li>
            <li><Link to="/celik-dolap" className="hover:text-white transition">Çelik Dolap</Link></li>
            <li><Link to="/iletisim" className="hover:text-white transition">İletişim</Link></li>
          </ul>
        </div>
        <div>
          <h3 className="text-lg font-semibold mb-4">İletişim</h3>
          <ul className="space-y-2 text-gray-400">
            <li>Tel: +90 544 565 52 02</li>
            <li>WhatsApp: +90 533 317 10 72</li>
            <li>Email: info@gursancelik.com</li>
          </ul>
        </div>
      </div>
      <div className="border-t border-gray-800 mt-8 pt-8 text-center text-gray-400">
        <p>&copy; 2024 Gürsan Çelik. Tüm hakları saklıdır.</p>
      </div>
    </div>
  </footer>
);

// Home Page
const HomePage = () => {
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [catRes, prodRes] = await Promise.all([
          apiClient.get('/categories'),
          apiClient.get('/products?limit=8')
        ]);
        setCategories(catRes.data);
        setProducts(prodRes.data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  return (
    <div>
      {/* Hero Section */}
      <section className="bg-gradient-to-r from-blue-600 to-blue-800 text-white py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h1 className="text-4xl md:text-5xl font-bold mb-6" data-testid="hero-title">
            Türkiye'nin Güvenilir<br />Çelik Kasa & Dolap Tedarikçisi
          </h1>
          <p className="text-xl text-blue-100 mb-8 max-w-2xl mx-auto">
            Değerli eşyalarınız için maksimum güvenlik. Sertifikalı ürünler, profesyonel hizmet.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link to="/celik-dolap" className="bg-white text-blue-600 px-8 py-3 rounded-lg font-semibold hover:bg-blue-50 transition" data-testid="hero-products-btn">
              Çelik Dolapları İncele
            </Link>
            <Link to="/iletisim" className="border-2 border-white text-white px-8 py-3 rounded-lg font-semibold hover:bg-white hover:text-blue-600 transition" data-testid="hero-contact-btn">
              Teklif Alın
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-16 bg-gray-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            {[
              { icon: ShieldCheck, title: "Güvenlik Sertifikalı", desc: "Tüm ürünlerimiz standartlara uygun" },
              { icon: Truck, title: "Hızlı Teslimat", desc: "İstanbul içi montajlı teslimat" },
              { icon: Phone, title: "7/24 Destek", desc: "WhatsApp üzerinden destek" },
              { icon: Award, title: "Güvenilir Markalar", desc: "Dünya lideri markaların bayisi" },
            ].map((feature, i) => (
              <div key={i} className="bg-white p-6 rounded-xl shadow-sm text-center">
                <feature.icon className="h-12 w-12 text-blue-600 mx-auto mb-4" />
                <h3 className="font-semibold text-lg mb-2">{feature.title}</h3>
                <p className="text-gray-600">{feature.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Categories Section */}
      {categories.length > 0 && (
        <section className="py-16">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-3xl font-bold text-center mb-12" data-testid="categories-title">Çelik Dolap Kategorileri</h2>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
              {categories.map((cat) => (
                <Link
                  key={cat.id}
                  to={`/celik-dolap/${cat.slug}`}
                  className="bg-blue-50 hover:bg-blue-100 p-4 rounded-xl text-center transition group"
                  data-testid={`category-${cat.slug}`}
                >
                  <Package className="h-8 w-8 text-blue-600 mx-auto mb-2 group-hover:scale-110 transition" />
                  <span className="font-medium text-gray-800">{cat.name}</span>
                </Link>
              ))}
            </div>
            <div className="text-center mt-8">
              <Link to="/celik-dolap" className="text-blue-600 hover:text-blue-700 font-medium inline-flex items-center gap-1">
                Tüm Kategoriler <ChevronRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </section>
      )}

      {/* Featured Products */}
      {products.length > 0 && (
        <section className="py-16 bg-gray-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <h2 className="text-3xl font-bold text-center mb-12" data-testid="featured-products-title">Öne Çıkan Ürünler</h2>
            {loading ? (
              <div className="text-center py-12">
                <Loader2 className="h-8 w-8 animate-spin mx-auto text-blue-600" />
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                {products.slice(0, 8).map((product) => (
                  <ProductCard key={product.id} product={product} />
                ))}
              </div>
            )}
            <div className="text-center mt-8">
              <Link to="/celik-dolap" className="bg-blue-600 text-white px-8 py-3 rounded-lg font-semibold hover:bg-blue-700 transition inline-block" data-testid="view-all-products-btn">
                Tüm Ürünleri Gör
              </Link>
            </div>
          </div>
        </section>
      )}

      {/* CTA Section */}
      <section className="py-16 bg-blue-600 text-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h2 className="text-3xl font-bold mb-4">Size Özel Teklif Hazırlayalım</h2>
          <p className="text-blue-100 mb-8">İhtiyacınıza uygun en iyi ürünü bulmak için uzman ekibimiz size yardımcı olmaya hazır.</p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link to="/iletisim" className="bg-white text-blue-600 px-8 py-3 rounded-lg font-semibold hover:bg-blue-50 transition">
              Teklif Formu
            </Link>
            <a href="tel:+905445655202" className="border-2 border-white text-white px-8 py-3 rounded-lg font-semibold hover:bg-white hover:text-blue-600 transition">
              Hemen Arayın
            </a>
          </div>
        </div>
      </section>
    </div>
  );
};

// Product Card Component
const ProductCard = ({ product }) => {
  const imageUrl = product.local_image 
    ? `${BACKEND_URL}${product.local_image}` 
    : product.image_url || '/placeholder.jpg';

  return (
    <Link
      to={`/urun/${product.slug}`}
      className="bg-white rounded-xl shadow-sm overflow-hidden hover:shadow-lg transition group"
      data-testid={`product-${product.slug}`}
    >
      <div className="aspect-square bg-gray-100 relative overflow-hidden">
        <img
          src={imageUrl}
          alt={product.name}
          className="w-full h-full object-cover group-hover:scale-105 transition"
          onError={(e) => { e.target.src = '/placeholder.jpg'; }}
        />
        {product.category_name && (
          <span className="absolute top-2 left-2 bg-blue-600 text-white text-xs px-2 py-1 rounded">
            {product.category_name}
          </span>
        )}
      </div>
      <div className="p-4">
        <h3 className="font-semibold text-gray-800 mb-2 line-clamp-2">{product.name}</h3>
        <p className="text-blue-600 font-medium">{product.price}</p>
      </div>
    </Link>
  );
};

// Steel Cabinet Page (Çelik Dolap)
const SteelCabinetPage = () => {
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState(null);
  const { slug } = useParams();

  useEffect(() => {
    const fetchCategories = async () => {
      try {
        const res = await apiClient.get('/categories');
        setCategories(res.data);
        
        if (slug) {
          const cat = res.data.find(c => c.slug === slug);
          if (cat) setSelectedCategory(cat.id);
        }
      } catch (e) {
        console.error(e);
      }
    };
    fetchCategories();
  }, [slug]);

  useEffect(() => {
    const fetchProducts = async () => {
      setLoading(true);
      try {
        const url = selectedCategory 
          ? `/products?category_id=${selectedCategory}&limit=100`
          : '/products?limit=100';
        const res = await apiClient.get(url);
        setProducts(res.data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchProducts();
  }, [selectedCategory]);

  const selectedCat = categories.find(c => c.id === selectedCategory);

  return (
    <div className="py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Breadcrumb */}
        <nav className="text-sm mb-6">
          <Link to="/" className="text-gray-500 hover:text-blue-600">Ana Sayfa</Link>
          <span className="mx-2 text-gray-400">/</span>
          <span className="text-gray-900">Çelik Dolap</span>
          {selectedCat && (
            <>
              <span className="mx-2 text-gray-400">/</span>
              <span className="text-gray-900">{selectedCat.name}</span>
            </>
          )}
        </nav>

        <h1 className="text-3xl font-bold mb-8" data-testid="page-title">
          {selectedCat ? selectedCat.name : 'Çelik Dolap Modelleri'}
        </h1>

        {/* Category Filter */}
        <div className="mb-8">
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setSelectedCategory(null)}
              className={`px-4 py-2 rounded-lg font-medium transition ${
                !selectedCategory ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
              }`}
              data-testid="filter-all"
            >
              Tümü
            </button>
            {categories.map((cat) => (
              <button
                key={cat.id}
                onClick={() => setSelectedCategory(cat.id)}
                className={`px-4 py-2 rounded-lg font-medium transition ${
                  selectedCategory === cat.id ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
                data-testid={`filter-${cat.slug}`}
              >
                {cat.name}
              </button>
            ))}
          </div>
        </div>

        {/* Products Grid */}
        {loading ? (
          <div className="text-center py-12">
            <Loader2 className="h-8 w-8 animate-spin mx-auto text-blue-600" />
            <p className="mt-4 text-gray-600">Ürünler yükleniyor...</p>
          </div>
        ) : products.length === 0 ? (
          <div className="text-center py-12 bg-gray-50 rounded-xl">
            <Package className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <p className="text-gray-600">Bu kategoride henüz ürün bulunmuyor.</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {products.map((product) => (
              <ProductCard key={product.id} product={product} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// Product Detail Page
const ProductDetailPage = () => {
  const { slug } = useParams();
  const [product, setProduct] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchProduct = async () => {
      try {
        const res = await apiClient.get(`/products/slug/${slug}`);
        setProduct(res.data);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };
    fetchProduct();
  }, [slug]);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
      </div>
    );
  }

  if (!product) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-bold mb-4">Ürün Bulunamadı</h2>
          <Link to="/celik-dolap" className="text-blue-600 hover:underline">Ürünlere Dön</Link>
        </div>
      </div>
    );
  }

  const imageUrl = product.local_image 
    ? `${BACKEND_URL}${product.local_image}` 
    : product.image_url || '/placeholder.jpg';

  return (
    <div className="py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <button onClick={() => navigate(-1)} className="flex items-center gap-2 text-gray-600 hover:text-blue-600 mb-6" data-testid="back-btn">
          <ArrowLeft className="h-4 w-4" /> Geri
        </button>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-12">
          <div className="bg-gray-100 rounded-xl overflow-hidden">
            <img
              src={imageUrl}
              alt={product.name}
              className="w-full h-auto object-cover"
              onError={(e) => { e.target.src = '/placeholder.jpg'; }}
            />
          </div>

          <div>
            {product.category_name && (
              <span className="text-blue-600 text-sm font-medium">{product.category_name}</span>
            )}
            <h1 className="text-3xl font-bold mt-2 mb-4" data-testid="product-name">{product.name}</h1>
            <p className="text-2xl text-blue-600 font-bold mb-6">{product.price}</p>

            {product.description && (
              <div className="prose prose-gray mb-8">
                <p className="text-gray-600">{product.description}</p>
              </div>
            )}

            <div className="space-y-4">
              <a
                href={`https://api.whatsapp.com/send?phone=+905333171072&text=Merhaba, ${product.name} hakkında bilgi almak istiyorum.`}
                target="_blank"
                rel="noopener noreferrer"
                className="w-full bg-green-500 text-white py-3 rounded-lg font-semibold hover:bg-green-600 transition flex items-center justify-center gap-2"
                data-testid="whatsapp-btn"
              >
                <Phone className="h-5 w-5" /> WhatsApp ile Bilgi Al
              </a>
              <Link
                to="/iletisim"
                className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold hover:bg-blue-700 transition block text-center"
                data-testid="contact-btn"
              >
                Teklif İste
              </Link>
            </div>

            {product.source_url && (
              <p className="mt-6 text-sm text-gray-500">
                Kaynak: <a href={product.source_url} target="_blank" rel="noopener noreferrer" className="text-blue-600 hover:underline">Gökerler</a>
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

// Contact Page
const ContactPage = () => (
  <div className="py-16">
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
      <h1 className="text-3xl font-bold text-center mb-8" data-testid="contact-title">İletişim</h1>
      
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="bg-white p-8 rounded-xl shadow-sm">
          <h2 className="text-xl font-semibold mb-6">Bize Ulaşın</h2>
          <div className="space-y-4">
            <div>
              <p className="text-gray-600">Telefon</p>
              <a href="tel:+905445655202" className="text-lg font-medium text-blue-600">+90 544 565 52 02</a>
            </div>
            <div>
              <p className="text-gray-600">WhatsApp</p>
              <a href="https://api.whatsapp.com/send?phone=+905333171072" className="text-lg font-medium text-green-600">+90 533 317 10 72</a>
            </div>
            <div>
              <p className="text-gray-600">E-posta</p>
              <a href="mailto:info@gursancelik.com" className="text-lg font-medium text-blue-600">info@gursancelik.com</a>
            </div>
          </div>
        </div>

        <div className="bg-white p-8 rounded-xl shadow-sm">
          <h2 className="text-xl font-semibold mb-6">Çalışma Saatleri</h2>
          <div className="space-y-2 text-gray-600">
            <p>Pazartesi - Cuma: 09:00 - 18:00</p>
            <p>Cumartesi: 09:00 - 14:00</p>
            <p>Pazar: Kapalı</p>
          </div>
          <div className="mt-6">
            <a
              href="https://api.whatsapp.com/send?phone=+905333171072&text=Merhaba, bilgi almak istiyorum."
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2 bg-green-500 text-white px-6 py-3 rounded-lg font-semibold hover:bg-green-600 transition"
            >
              <Phone className="h-5 w-5" /> WhatsApp'tan Yazın
            </a>
          </div>
        </div>
      </div>
    </div>
  </div>
);

// Admin Login Page
const AdminLoginPage = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const { login, isAdmin } = useAuth();
  const navigate = useNavigate();

  if (isAdmin) {
    return <Navigate to="/admin" replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const res = await apiClient.post('/admin/login', { username, password });
      login(res.data.access_token);
      navigate('/admin');
    } catch (e) {
      setError(e.response?.data?.detail || 'Giriş başarısız');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-[60vh] flex items-center justify-center py-12">
      <div className="bg-white p-8 rounded-xl shadow-lg w-full max-w-md">
        <h1 className="text-2xl font-bold text-center mb-6" data-testid="login-title">Admin Girişi</h1>
        
        {error && (
          <div className="bg-red-50 text-red-600 p-4 rounded-lg mb-4" data-testid="login-error">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Kullanıcı Adı</label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
              data-testid="username-input"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Şifre</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              required
              data-testid="password-input"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-blue-600 text-white py-3 rounded-lg font-semibold hover:bg-blue-700 transition disabled:opacity-50 flex items-center justify-center gap-2"
            data-testid="login-submit"
          >
            {loading ? <Loader2 className="h-5 w-5 animate-spin" /> : <LogIn className="h-5 w-5" />}
            Giriş Yap
          </button>
        </form>
      </div>
    </div>
  );
};

// Admin Dashboard
const AdminDashboard = () => {
  const { isAdmin } = useAuth();
  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [scrapeStatus, setScrapeStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [scraping, setScraping] = useState(false);
  const [activeTab, setActiveTab] = useState('overview');
  const [editingProduct, setEditingProduct] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [catRes, prodRes, statusRes] = await Promise.all([
        apiClient.get('/categories'),
        apiClient.get('/products?limit=500'),
        apiClient.get('/scrape/status')
      ]);
      setCategories(catRes.data);
      setProducts(prodRes.data);
      setScrapeStatus(statusRes.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleScrape = async () => {
    if (!window.confirm('Gokerler sitesinden ürünler çekilecek. Devam etmek istiyor musunuz?')) return;
    
    setScraping(true);
    try {
      const res = await apiClient.post('/scrape/gokerler');
      alert(`Tamamlandı! ${res.data.categories_added} kategori, ${res.data.products_added} ürün eklendi.`);
      fetchData();
    } catch (e) {
      alert('Hata: ' + (e.response?.data?.detail || e.message));
    } finally {
      setScraping(false);
    }
  };

  const handleDeleteProduct = async (productId) => {
    if (!window.confirm('Bu ürünü silmek istediğinize emin misiniz?')) return;
    
    try {
      await apiClient.delete(`/products/${productId}`);
      setProducts(products.filter(p => p.id !== productId));
    } catch (e) {
      alert('Silme hatası: ' + (e.response?.data?.detail || e.message));
    }
  };

  const handleDeleteCategory = async (categoryId) => {
    if (!window.confirm('Bu kategori ve içindeki tüm ürünler silinecek. Emin misiniz?')) return;
    
    try {
      await apiClient.delete(`/categories/${categoryId}`);
      fetchData();
    } catch (e) {
      alert('Silme hatası: ' + (e.response?.data?.detail || e.message));
    }
  };

  const handleUpdateProduct = async (productId, data) => {
    try {
      await apiClient.put(`/products/${productId}`, data);
      setEditingProduct(null);
      fetchData();
    } catch (e) {
      alert('Güncelleme hatası: ' + (e.response?.data?.detail || e.message));
    }
  };

  if (!isAdmin) {
    return <Navigate to="/admin/login" replace />;
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-blue-600" />
      </div>
    );
  }

  const filteredProducts = products.filter(p => 
    p.name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <h1 className="text-3xl font-bold mb-8" data-testid="admin-title">Admin Panel</h1>

        {/* Tabs */}
        <div className="flex gap-4 mb-8 border-b">
          {['overview', 'products', 'categories'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-2 font-medium border-b-2 transition ${
                activeTab === tab ? 'border-blue-600 text-blue-600' : 'border-transparent text-gray-600 hover:text-gray-900'
              }`}
              data-testid={`tab-${tab}`}
            >
              {tab === 'overview' ? 'Genel Bakış' : tab === 'products' ? 'Ürünler' : 'Kategoriler'}
            </button>
          ))}
        </div>

        {/* Overview Tab */}
        {activeTab === 'overview' && (
          <div className="space-y-8">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="bg-white p-6 rounded-xl shadow-sm">
                <h3 className="text-lg font-semibold mb-2">Toplam Kategori</h3>
                <p className="text-3xl font-bold text-blue-600" data-testid="total-categories">{categories.length}</p>
              </div>
              <div className="bg-white p-6 rounded-xl shadow-sm">
                <h3 className="text-lg font-semibold mb-2">Toplam Ürün</h3>
                <p className="text-3xl font-bold text-blue-600" data-testid="total-products">{products.length}</p>
              </div>
              <div className="bg-white p-6 rounded-xl shadow-sm">
                <h3 className="text-lg font-semibold mb-2">Gökerler Ürünleri</h3>
                <p className="text-3xl font-bold text-green-600" data-testid="gokerler-products">{scrapeStatus?.gokerler_products || 0}</p>
              </div>
            </div>

            <div className="bg-white p-6 rounded-xl shadow-sm">
              <h3 className="text-xl font-semibold mb-4">Gökerler'den Ürün Çek</h3>
              <p className="text-gray-600 mb-4">gokerler.com sitesinden tüm ürünleri ve kategorileri otomatik olarak çekin.</p>
              <button
                onClick={handleScrape}
                disabled={scraping}
                className="bg-green-600 text-white px-6 py-3 rounded-lg font-semibold hover:bg-green-700 transition disabled:opacity-50 flex items-center gap-2"
                data-testid="scrape-btn"
              >
                {scraping ? <Loader2 className="h-5 w-5 animate-spin" /> : <Plus className="h-5 w-5" />}
                {scraping ? 'Ürünler Çekiliyor...' : 'Ürünleri Çek'}
              </button>
            </div>
          </div>
        )}

        {/* Products Tab */}
        {activeTab === 'products' && (
          <div>
            <div className="mb-6">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
                <input
                  type="text"
                  placeholder="Ürün ara..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500"
                  data-testid="search-input"
                />
              </div>
            </div>

            <div className="bg-white rounded-xl shadow-sm overflow-hidden">
              <table className="w-full">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">Görsel</th>
                    <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">Ürün Adı</th>
                    <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">Kategori</th>
                    <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">Kaynak</th>
                    <th className="px-4 py-3 text-left text-sm font-semibold text-gray-600">İşlemler</th>
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {filteredProducts.slice(0, 50).map((product) => (
                    <tr key={product.id} className="hover:bg-gray-50">
                      <td className="px-4 py-3">
                        <img
                          src={product.local_image ? `${BACKEND_URL}${product.local_image}` : product.image_url || '/placeholder.jpg'}
                          alt={product.name}
                          className="w-12 h-12 object-cover rounded"
                          onError={(e) => { e.target.src = '/placeholder.jpg'; }}
                        />
                      </td>
                      <td className="px-4 py-3">
                        <Link to={`/urun/${product.slug}`} className="text-blue-600 hover:underline">
                          {product.name}
                        </Link>
                      </td>
                      <td className="px-4 py-3 text-gray-600">{product.category_name}</td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-1 text-xs rounded ${product.source === 'gokerler' ? 'bg-green-100 text-green-700' : 'bg-blue-100 text-blue-700'}`}>
                          {product.source}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex gap-2">
                          <button
                            onClick={() => setEditingProduct(product)}
                            className="p-1 text-blue-600 hover:bg-blue-50 rounded"
                            data-testid={`edit-${product.id}`}
                          >
                            <Edit className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => handleDeleteProduct(product.id)}
                            className="p-1 text-red-600 hover:bg-red-50 rounded"
                            data-testid={`delete-${product.id}`}
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {filteredProducts.length > 50 && (
                <div className="p-4 text-center text-gray-600 bg-gray-50">
                  Toplam {filteredProducts.length} ürün (ilk 50 gösteriliyor)
                </div>
              )}
            </div>
          </div>
        )}

        {/* Categories Tab */}
        {activeTab === 'categories' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {categories.map((cat) => (
              <div key={cat.id} className="bg-white p-6 rounded-xl shadow-sm">
                <div className="flex justify-between items-start mb-4">
                  <div>
                    <h3 className="font-semibold text-lg">{cat.name}</h3>
                    <p className="text-sm text-gray-500">{cat.slug}</p>
                  </div>
                  <button
                    onClick={() => handleDeleteCategory(cat.id)}
                    className="p-1 text-red-600 hover:bg-red-50 rounded"
                    data-testid={`delete-cat-${cat.id}`}
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <p className="text-sm text-gray-600 mb-4">{cat.description}</p>
                <div className="flex justify-between items-center">
                  <span className={`px-2 py-1 text-xs rounded ${cat.source === 'gokerler' ? 'bg-green-100 text-green-700' : 'bg-blue-100 text-blue-700'}`}>
                    {cat.source}
                  </span>
                  <span className="text-sm text-gray-500">
                    {products.filter(p => p.category_id === cat.id).length} ürün
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Edit Product Modal */}
        {editingProduct && (
          <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-xl p-6 w-full max-w-lg max-h-[90vh] overflow-y-auto">
              <h2 className="text-xl font-bold mb-4">Ürün Düzenle</h2>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const formData = new FormData(e.target);
                  handleUpdateProduct(editingProduct.id, {
                    name: formData.get('name'),
                    description: formData.get('description'),
                    price: formData.get('price'),
                  });
                }}
                className="space-y-4"
              >
                <div>
                  <label className="block text-sm font-medium mb-1">Ürün Adı</label>
                  <input
                    name="name"
                    defaultValue={editingProduct.name}
                    className="w-full px-4 py-2 border rounded-lg"
                    required
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Açıklama</label>
                  <textarea
                    name="description"
                    defaultValue={editingProduct.description}
                    className="w-full px-4 py-2 border rounded-lg h-32"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-1">Fiyat</label>
                  <input
                    name="price"
                    defaultValue={editingProduct.price}
                    className="w-full px-4 py-2 border rounded-lg"
                  />
                </div>
                <div className="flex gap-4">
                  <button
                    type="submit"
                    className="flex-1 bg-blue-600 text-white py-2 rounded-lg font-semibold hover:bg-blue-700"
                  >
                    Kaydet
                  </button>
                  <button
                    type="button"
                    onClick={() => setEditingProduct(null)}
                    className="flex-1 bg-gray-100 text-gray-700 py-2 rounded-lg font-semibold hover:bg-gray-200"
                  >
                    İptal
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// Main App
function App() {
  return (
    <AuthProvider>
      <div className="App min-h-screen flex flex-col bg-gray-50">
        <BrowserRouter>
          <Header />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/celik-dolap" element={<SteelCabinetPage />} />
              <Route path="/celik-dolap/:slug" element={<SteelCabinetPage />} />
              <Route path="/urun/:slug" element={<ProductDetailPage />} />
              <Route path="/iletisim" element={<ContactPage />} />
              <Route path="/admin/login" element={<AdminLoginPage />} />
              <Route path="/admin" element={<AdminDashboard />} />
            </Routes>
          </main>
          <Footer />
        </BrowserRouter>
      </div>
    </AuthProvider>
  );
}

export default App;
