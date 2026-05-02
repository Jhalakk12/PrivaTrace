import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import AuthModal from '../Auth/AuthModal';
import {
  Shield, FileText, Eye, Lock, Cloud, MessageCircle,
  ArrowRight, CheckCircle, Zap, Globe, Server, ChevronRight,
  FileSearch, UserX, FileCode, Fingerprint, LogIn
} from 'lucide-react';

/* ─── Design tokens (mirrors index.css vars) ─────────────────────────────── */
const C = {
  primary:  '#8b5cf6',
  secondary:'#3b82f6',
  bg:       '#0f172a',
  card:     'rgba(30,41,59,0.7)',
  border:   'rgba(255,255,255,0.08)',
  muted:    '#94a3b8',
  text:     '#f8fafc',
  green:    '#10b981',
  amber:    '#f59e0b',
};

/* ─── Tiny reusable helpers ───────────────────────────────────────────────── */
const GradText = ({ children }) => (
  <span style={{ background: `linear-gradient(135deg, ${C.primary}, ${C.secondary})`, WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', backgroundClip: 'text' }}>
    {children}
  </span>
);

const Card = ({ children, style = {} }) => (
  <div style={{
    background: C.card, backdropFilter: 'blur(12px)', border: `1px solid ${C.border}`,
    borderRadius: 20, padding: '1.8rem', ...style
  }}>
    {children}
  </div>
);

/* ─── Section: Hero ───────────────────────────────────────────────────────── */
const Hero = ({ onEnter }) => (
  <section style={{ position: 'relative', textAlign: 'center', padding: '7rem 2rem 5rem', overflow: 'hidden' }}>
    {/* Decorative orbs */}
    <div style={{ position:'absolute', top:-200, left:'20%', width:600, height:600, background:'radial-gradient(circle, rgba(139,92,246,0.18) 0%, transparent 70%)', pointerEvents:'none' }}/>
    <div style={{ position:'absolute', top:100, right:'10%', width:400, height:400, background:'radial-gradient(circle, rgba(59,130,246,0.14) 0%, transparent 70%)', pointerEvents:'none' }}/>

    {/* Badge */}
    <div style={{ display:'inline-flex', alignItems:'center', gap:'0.5rem', background:'rgba(139,92,246,0.12)', border:`1px solid rgba(139,92,246,0.35)`, borderRadius:100, padding:'0.4rem 1.1rem', marginBottom:'2rem', fontSize:'0.82rem', color: C.primary, fontWeight:600 }}>
      <Zap size={13} fill={C.primary}/> On-Premise · Zero Cloud Exposure · Open Source
    </div>

    <h1 style={{ fontSize: 'clamp(2.4rem, 6vw, 4.2rem)', fontWeight:900, lineHeight:1.1, marginBottom:'1.5rem', letterSpacing:'-1.5px' }}>
      Redact PII Before It <br/><GradText>Becomes a Breach</GradText>
    </h1>

    <p style={{ fontSize:'1.15rem', color: C.muted, maxWidth:600, margin:'0 auto 2.5rem', lineHeight:1.7 }}>
      PrivaTrace detects and removes Personally Identifiable Information from documents, images,
      and structured data — entirely on your own infrastructure.
      Your data never leaves the building.
    </p>

    <div style={{ display:'flex', gap:'1rem', justifyContent:'center', flexWrap:'wrap' }}>
      <button onClick={onEnter} style={{
        background:`linear-gradient(135deg, ${C.primary}, ${C.secondary})`, color:'#fff',
        border:'none', padding:'0.9rem 2rem', borderRadius:14, fontWeight:700,
        fontSize:'1rem', cursor:'pointer', display:'flex', alignItems:'center', gap:'0.5rem',
        boxShadow:`0 8px 30px rgba(139,92,246,0.4)`, transition:'transform 0.2s, filter 0.2s'
      }}
        onMouseEnter={e=>{ e.currentTarget.style.transform='translateY(-3px)'; e.currentTarget.style.filter='brightness(1.1)'; }}
        onMouseLeave={e=>{ e.currentTarget.style.transform=''; e.currentTarget.style.filter=''; }}
      >
        Launch App <ArrowRight size={18}/>
      </button>
      <a href="https://github.com/Jhalakk12/PrivaTrace" target="_blank" rel="noreferrer" style={{
        background:'transparent', color: C.text, border:`1px solid ${C.border}`,
        padding:'0.9rem 2rem', borderRadius:14, fontWeight:600, fontSize:'1rem',
        cursor:'pointer', display:'flex', alignItems:'center', gap:'0.5rem', textDecoration:'none',
        backdropFilter:'blur(8px)', transition:'border-color 0.2s'
      }}
        onMouseEnter={e=>{ e.currentTarget.style.borderColor=C.primary; }}
        onMouseLeave={e=>{ e.currentTarget.style.borderColor=C.border; }}
      >
        View on GitHub <ChevronRight size={18}/>
      </a>
    </div>

    {/* Hero visual — animated terminal card */}
    <HeroVisual />
  </section>
);

const HeroVisual = () => {
  const entities = [
    { label: 'PERSON',        color: C.primary,   val: 'Arjun Sharma' },
    { label: 'AADHAR',        color: '#ec4899',    val: '1234 5678 9012' },
    { label: 'EMAIL',         color: C.secondary,  val: 'arjun@company.in' },
    { label: 'PHONE',         color: C.green,      val: '+91 9876543210' },
    { label: 'PAN',           color: C.amber,      val: 'ABCDE1234F' },
    { label: 'BANK_ACCOUNT',  color: '#f97316',    val: '1357246813572468' },
  ];

  return (
    <div style={{ marginTop:'4rem', display:'flex', justifyContent:'center', gap:'1.5rem', flexWrap:'wrap' }}>
      {/* Before card */}
      <Card style={{ width:280, textAlign:'left', flexShrink:0 }}>
        <div style={{ display:'flex', alignItems:'center', gap:'0.5rem', marginBottom:'1.2rem', color: C.muted, fontSize:'0.78rem', textTransform:'uppercase', letterSpacing:'1px' }}>
          <FileText size={14}/> Original Document
        </div>
        {entities.map(e => (
          <div key={e.label} style={{ marginBottom:'0.5rem', fontSize:'0.82rem', color: C.muted }}>
            <span style={{ color: C.text, marginRight:4 }}>{e.label}:</span>
            <span style={{ color: e.color, fontFamily:'monospace' }}>{e.val}</span>
          </div>
        ))}
      </Card>

      {/* Arrow */}
      <div style={{ display:'flex', alignItems:'center', color: C.primary }}>
        <div style={{ display:'flex', flexDirection:'column', alignItems:'center', gap:'0.4rem' }}>
          <div style={{ width:2, height:50, background:`linear-gradient(to bottom, transparent, ${C.primary})` }}/>
          <Shield size={32} fill={C.primary} style={{ filter:`drop-shadow(0 0 12px ${C.primary})` }}/>
          <div style={{ width:2, height:50, background:`linear-gradient(to top, transparent, ${C.primary})` }}/>
        </div>
      </div>

      {/* After card */}
      <Card style={{ width:280, textAlign:'left', flexShrink:0 }}>
        <div style={{ display:'flex', alignItems:'center', gap:'0.5rem', marginBottom:'1.2rem', color: C.green, fontSize:'0.78rem', textTransform:'uppercase', letterSpacing:'1px' }}>
          <CheckCircle size={14}/> Redacted Output
        </div>
        {entities.map(e => (
          <div key={e.label} style={{ marginBottom:'0.5rem', fontSize:'0.82rem', color: C.muted }}>
            <span style={{ color: C.text, marginRight:4 }}>{e.label}:</span>
            <span style={{ background:'rgba(139,92,246,0.2)', border:`1px solid rgba(139,92,246,0.4)`, borderRadius:4, padding:'1px 6px', fontFamily:'monospace', color: C.primary, fontSize:'0.8rem' }}>
              {'{' + e.label + '}'}
            </span>
          </div>
        ))}
      </Card>
    </div>
  );
};

/* ─── Section: Stats bar ─────────────────────────────────────────────────── */
const Stats = () => (
  <div style={{ borderTop:`1px solid ${C.border}`, borderBottom:`1px solid ${C.border}`, padding:'2rem 2rem', display:'flex', justifyContent:'center', gap:'1px', flexWrap:'wrap', background:'rgba(15,23,42,0.4)' }}>
    {[
      { val: '20+', label: 'PII Entity Types' },
      { val: 'EN + HI', label: 'Multilingual' },
      { val: '100%', label: 'On-Premise' },
      { val: '3-Layer', label: 'Idempotency' },
      { val: '<2s', label: 'Avg. Analysis Time' },
    ].map((s, i) => (
      <div key={i} style={{ flex:'1 1 140px', textAlign:'center', padding:'0.5rem 1.5rem', borderRight: i < 4 ? `1px solid ${C.border}` : 'none' }}>
        <div style={{ fontSize:'1.9rem', fontWeight:800, background:`linear-gradient(135deg, ${C.primary}, ${C.secondary})`, WebkitBackgroundClip:'text', WebkitTextFillColor:'transparent' }}>{s.val}</div>
        <div style={{ color: C.muted, fontSize:'0.82rem', marginTop:2 }}>{s.label}</div>
      </div>
    ))}
  </div>
);

/* ─── Section: Features ──────────────────────────────────────────────────── */
const features = [
  {
    icon: <UserX size={26} color={C.primary}/>,
    title: 'Precision Redaction',
    desc: 'Token-based output — {PERSON}, {EMAIL}, {PHONE_2}. Each entity individually toggle-able with custom aliases before committing.',
  },
  {
    icon: <Globe size={26} color={C.secondary}/>,
    title: 'Multilingual — EN + HI',
    desc: 'Devanagari Unicode fast-path + langdetect fallback. Mixed Hindi+English documents handled in a single pass with Devanagari digit support.',
  },
  {
    icon: <FileSearch size={26} color='#ec4899'/>,
    title: 'Universal File Support',
    desc: 'PDF (visual burn-in), PNG/JPG (pixel-level boxes), DOCX, PPTX, XLSX, CSV, JSON, TXT, HTML — one pipeline handles all.',
  },
  {
    icon: <MessageCircle size={26} color={C.green}/>,
    title: 'Secure Chat',
    desc: 'Type a prompt with PII. Backend redacts before forwarding to Ollama LLM. The LLM never sees real personal data. Response is re-identified.',
  },
  {
    icon: <Cloud size={26} color={C.amber}/>,
    title: 'Cloud Forge (S3)',
    desc: 'S3 Sentinel polls uploads/ every 8 seconds. Human-in-the-loop review queue with presigned download after finalize.',
  },
  {
    icon: <Server size={26} color='#f97316'/>,
    title: 'SIEM-Ready Logging',
    desc: 'ECS-structured JSON logs on every request and event. Ingestible directly by Splunk, Microsoft Sentinel, Elastic, and QRadar.',
  },
];

const Features = () => (
  <section style={{ padding:'5rem 2rem', maxWidth:1100, margin:'0 auto' }}>
    <div style={{ textAlign:'center', marginBottom:'3.5rem' }}>
      <h2 style={{ fontSize:'clamp(1.8rem,4vw,2.6rem)', fontWeight:800, marginBottom:'1rem', letterSpacing:'-0.5px' }}>
        Everything You Need to <GradText>Protect Privacy</GradText>
      </h2>
      <p style={{ color: C.muted, maxWidth:520, margin:'0 auto', lineHeight:1.7 }}>
        A complete, self-hosted redaction platform — no SaaS, no API keys to a third party, no data egress.
      </p>
    </div>
    <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit, minmax(300px, 1fr))', gap:'1.2rem' }}>
      {features.map((f, i) => (
        <Card key={i} style={{ transition:'transform 0.2s, box-shadow 0.2s' }}
          onMouseEnter={e=>{ e.currentTarget.style.transform='translateY(-4px)'; e.currentTarget.style.boxShadow=`0 16px 40px rgba(139,92,246,0.18)`; }}
          onMouseLeave={e=>{ e.currentTarget.style.transform=''; e.currentTarget.style.boxShadow=''; }}
        >
          <div style={{ width:52, height:52, borderRadius:14, background:'rgba(255,255,255,0.04)', border:`1px solid ${C.border}`, display:'flex', alignItems:'center', justifyContent:'center', marginBottom:'1.2rem' }}>
            {f.icon}
          </div>
          <h3 style={{ fontWeight:700, marginBottom:'0.6rem', fontSize:'1.05rem' }}>{f.title}</h3>
          <p style={{ color: C.muted, lineHeight:1.65, fontSize:'0.9rem' }}>{f.desc}</p>
        </Card>
      ))}
    </div>
  </section>
);

/* ─── Section: PII Entity Types ──────────────────────────────────────────── */
const entities = [
  ['PERSON','#8b5cf6'], ['EMAIL','#3b82f6'], ['PHONE','#10b981'], ['AADHAR','#ec4899'],
  ['PAN','#f59e0b'], ['BANK_ACCOUNT','#f97316'], ['IFSC_CODE','#06b6d4'], ['UPI_ID','#a3e635'],
  ['GSTIN','#e879f9'], ['PASSPORT','#fb7185'], ['VOTER_ID','#34d399'], ['DRIVING_LICENSE','#60a5fa'],
  ['ADDRESS','#fbbf24'], ['VEHICLE_REG','#c084fc'], ['RATION_CARD','#f472b6'], ['ESI_NUMBER','#4ade80'],
  ['EPFO_UAN','#38bdf8'], ['PIN_CODE','#facc15'], ['ORG','#a78bfa'], ['CREDIT_CARD','#fb923c'],
];

const EntityTypes = () => (
  <section style={{ padding:'4rem 2rem', background:'rgba(30,41,59,0.3)', borderTop:`1px solid ${C.border}`, borderBottom:`1px solid ${C.border}` }}>
    <div style={{ maxWidth:900, margin:'0 auto', textAlign:'center' }}>
      <h2 style={{ fontSize:'1.6rem', fontWeight:800, marginBottom:'0.7rem' }}>
        <GradText>20+ Entity Types</GradText> Detected Out of the Box
      </h2>
      <p style={{ color: C.muted, marginBottom:'2.5rem', fontSize:'0.9rem' }}>Including India-specific IDs with Devanagari digit support</p>
      <div style={{ display:'flex', flexWrap:'wrap', gap:'0.6rem', justifyContent:'center' }}>
        {entities.map(([name, color]) => (
          <span key={name} style={{
            background:`${color}18`, border:`1px solid ${color}55`,
            color, borderRadius:8, padding:'0.35rem 0.85rem',
            fontSize:'0.78rem', fontWeight:600, fontFamily:'monospace', letterSpacing:'0.3px'
          }}>
            {'{' + name + '}'}
          </span>
        ))}
      </div>
    </div>
  </section>
);

/* ─── Section: How It Works ──────────────────────────────────────────────── */
const steps = [
  { icon: <FileCode size={28} color={C.primary}/>, num:'01', title:'Upload Your File', desc:'Drag & drop or browse. Supports PDF, images, Office files, CSV, JSON, HTML and plain text up to 50 MB.' },
  { icon: <Fingerprint size={28} color={C.secondary}/>, num:'02', title:'AI Detects PII', desc:'Presidio NER + 20+ custom regex recognisers scan the document. Each entity is listed with its confidence score.' },
  { icon: <Eye size={28} color='#ec4899'/>, num:'03', title:'Review & Control', desc:'Toggle individual entities on/off. Set custom display aliases. Preview the redacted result before committing.' },
  { icon: <Lock size={28} color={C.green}/>, num:'04', title:'Download Redacted Output', desc:'Images and PDFs get pixel-level black-box burn-in. Text documents receive token substitution. Download instantly.' },
];

const HowItWorks = () => (
  <section style={{ padding:'5rem 2rem', maxWidth:1100, margin:'0 auto' }}>
    <div style={{ textAlign:'center', marginBottom:'3.5rem' }}>
      <h2 style={{ fontSize:'clamp(1.8rem,4vw,2.6rem)', fontWeight:800, marginBottom:'1rem', letterSpacing:'-0.5px' }}>
        How It Works
      </h2>
      <p style={{ color: C.muted, maxWidth:500, margin:'0 auto' }}>Four steps from raw document to clean, auditable redaction.</p>
    </div>
    <div style={{ display:'grid', gridTemplateColumns:'repeat(auto-fit, minmax(220px, 1fr))', gap:'1.2rem' }}>
      {steps.map((s, i) => (
        <div key={i} style={{ position:'relative' }}>
          <Card>
            <div style={{ fontSize:'3rem', fontWeight:900, color:`${C.primary}20`, lineHeight:1, marginBottom:'0.8rem', letterSpacing:'-2px' }}>{s.num}</div>
            <div style={{ marginBottom:'0.9rem' }}>{s.icon}</div>
            <h3 style={{ fontWeight:700, marginBottom:'0.5rem' }}>{s.title}</h3>
            <p style={{ color: C.muted, fontSize:'0.88rem', lineHeight:1.6 }}>{s.desc}</p>
          </Card>
          {i < steps.length - 1 && (
            <div style={{ display:'none', position:'absolute', top:'50%', right:-16, transform:'translateY(-50%)', color: C.primary, zIndex:1 }}>
              <ArrowRight size={20}/>
            </div>
          )}
        </div>
      ))}
    </div>
  </section>
);

/* ─── Section: Architecture pill ─────────────────────────────────────────── */
const ArchPill = () => (
  <section style={{ padding:'2rem 2rem 4rem', maxWidth:900, margin:'0 auto' }}>
    <Card style={{ display:'flex', flexWrap:'wrap', gap:'2rem', alignItems:'center', padding:'2.5rem 2.5rem' }}>
      <div style={{ flex:'1 1 300px' }}>
        <h3 style={{ fontWeight:800, fontSize:'1.3rem', marginBottom:'0.7rem' }}>Fully Self-Hosted Stack</h3>
        <p style={{ color: C.muted, lineHeight:1.7, fontSize:'0.9rem' }}>
          React + FastAPI + Presidio + Tesseract + Ollama — all running inside Docker Compose on your own machine or VM.
          Zero external dependencies at runtime.
        </p>
      </div>
      <div style={{ flex:'1 1 300px', display:'flex', flexWrap:'wrap', gap:'0.65rem' }}>
        {[
          ['React 18','#61dafb'], ['FastAPI','#009688'], ['Presidio','#8b5cf6'],
          ['spaCy','#09a3d5'], ['Tesseract','#f59e0b'], ['Ollama','#f97316'],
          ['Redis','#dc382d'], ['AWS S3','#ff9900'], ['Docker','#2496ed'],
        ].map(([name, color]) => (
          <span key={name} style={{ background:`${color}18`, border:`1px solid ${color}40`, color, borderRadius:8, padding:'0.3rem 0.75rem', fontSize:'0.8rem', fontWeight:600 }}>
            {name}
          </span>
        ))}
      </div>
    </Card>
  </section>
);

/* ─── Section: CTA ────────────────────────────────────────────────────────── */
const CTA = ({ onEnter }) => (
  <section style={{ padding:'5rem 2rem', textAlign:'center', position:'relative', overflow:'hidden' }}>
    <div style={{ position:'absolute', inset:0, background:'radial-gradient(circle at 50% 50%, rgba(139,92,246,0.12) 0%, transparent 70%)', pointerEvents:'none' }}/>
    <h2 style={{ fontSize:'clamp(1.8rem,4vw,2.6rem)', fontWeight:900, marginBottom:'1rem', letterSpacing:'-0.5px' }}>
      Ready to <GradText>Protect Your Data?</GradText>
    </h2>
    <p style={{ color: C.muted, maxWidth:480, margin:'0 auto 2.5rem', lineHeight:1.7 }}>
      No sign-up. No cloud. No data shared. Just launch and start redacting.
    </p>
    <button onClick={onEnter} style={{
      background:`linear-gradient(135deg, ${C.primary}, ${C.secondary})`, color:'#fff',
      border:'none', padding:'1rem 2.4rem', borderRadius:14, fontWeight:700,
      fontSize:'1.05rem', cursor:'pointer', display:'inline-flex', alignItems:'center', gap:'0.6rem',
      boxShadow:`0 12px 40px rgba(139,92,246,0.45)`, transition:'transform 0.2s, filter 0.2s'
    }}
      onMouseEnter={e=>{ e.currentTarget.style.transform='translateY(-3px)'; e.currentTarget.style.filter='brightness(1.1)'; }}
      onMouseLeave={e=>{ e.currentTarget.style.transform=''; e.currentTarget.style.filter=''; }}
    >
      Open PrivaTrace <ArrowRight size={20}/>
    </button>
  </section>
);

/* ─── Footer ─────────────────────────────────────────────────────────────── */
const Footer = () => (
  <footer style={{ borderTop:`1px solid ${C.border}`, padding:'2rem', textAlign:'center', color: C.muted, fontSize:'0.82rem' }}>
    <div style={{ display:'flex', alignItems:'center', justifyContent:'center', gap:'0.5rem', marginBottom:'0.5rem' }}>
      <Shield size={14} color={C.primary}/> <span style={{ fontWeight:700, color: C.text }}>PrivaTrace</span>
    </div>
    On-premise PII redaction · All processing local · No telemetry
  </footer>
);

/* ─── Page ────────────────────────────────────────────────────────────────── */
export default function LandingPage() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);

  const handleEnter = () => {
    if (user) {
      navigate('/app');
    } else {
      setIsAuthModalOpen(true);
    }
  };

  return (
    <div style={{ minHeight:'100vh', fontFamily:"'Outfit', sans-serif", color: C.text, overflowX:'hidden' }}>
      <AuthModal 
        isOpen={isAuthModalOpen} 
        onClose={() => setIsAuthModalOpen(false)} 
        onAuthSuccess={() => navigate('/app')}
      />
      
      {/* Navbar */}
      <nav style={{ position:'sticky', top:0, zIndex:100, display:'flex', alignItems:'center', justifyContent:'space-between', padding:'1.1rem 2rem', background:'rgba(15,23,42,0.85)', backdropFilter:'blur(20px)', borderBottom:`1px solid ${C.border}` }}>
        <div style={{ display:'flex', alignItems:'center', gap:'0.7rem' }}>
          <Shield size={22} color={C.primary} fill={C.primary} style={{ filter:`drop-shadow(0 0 8px ${C.primary})` }}/>
          <span style={{ fontWeight:800, fontSize:'1.2rem', letterSpacing:'-0.5px' }}>PrivaTrace</span>
        </div>
        <div style={{ display:'flex', gap:'0.5rem', alignItems: 'center' }}>
          <a href="#features" style={{ color: C.muted, textDecoration:'none', padding:'0.45rem 1rem', borderRadius:10, fontSize:'0.88rem', transition:'color 0.2s' }}
            onMouseEnter={e=>e.currentTarget.style.color=C.text}
            onMouseLeave={e=>e.currentTarget.style.color=C.muted}
          >Features</a>
          <a href="#how" style={{ color: C.muted, textDecoration:'none', padding:'0.45rem 1rem', borderRadius:10, fontSize:'0.88rem', transition:'color 0.2s' }}
            onMouseEnter={e=>e.currentTarget.style.color=C.text}
            onMouseLeave={e=>e.currentTarget.style.color=C.muted}
          >How It Works</a>
          
          {user ? (
            <div style={{ display: 'flex', gap: '0.8rem', alignItems: 'center' }}>
              <span style={{ color: C.muted, fontSize: '0.85rem', borderRight: `1px solid ${C.border}`, paddingRight: '0.8rem' }}>
                {user.email}
              </span>
              <button 
                onClick={logout}
                style={{ background: 'transparent', border: `1px solid ${C.border}`, color: C.text, padding: '0.5rem 1rem', borderRadius: 10, fontSize: '0.88rem', cursor: 'pointer' }}
              >
                Sign Out
              </button>
              <button onClick={handleEnter} style={{
                background:`linear-gradient(135deg, ${C.primary}, ${C.secondary})`, color:'#fff',
                border:'none', padding:'0.5rem 1.2rem', borderRadius:10, fontWeight:600,
                fontSize:'0.88rem', cursor:'pointer', display:'flex', alignItems:'center', gap:'0.4rem'
              }}>
                Dashboard <ArrowRight size={14}/>
              </button>
            </div>
          ) : (
            <button onClick={() => setIsAuthModalOpen(true)} style={{
              background:`linear-gradient(135deg, ${C.primary}, ${C.secondary})`, color:'#fff',
              border:'none', padding:'0.5rem 1.4rem', borderRadius:10, fontWeight:600,
              fontSize:'0.88rem', cursor:'pointer', display:'flex', alignItems:'center', gap:'0.4rem'
            }}>
              Sign In <LogIn size={14}/>
            </button>
          )}
        </div>
      </nav>

      <Hero onEnter={handleEnter}/>
      <Stats/>
      <div id="features"><Features/></div>
      <EntityTypes/>
      <div id="how"><HowItWorks/></div>
      <ArchPill/>
      <CTA onEnter={handleEnter}/>
      <Footer/>
    </div>
  );
}
