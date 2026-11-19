import { BrowserRouter, Link, NavLink, Route, Routes } from 'react-router-dom'
import { BookOpen, ClipboardList, ScanLine, ShieldCheck } from 'lucide-react'
import { ResolvePage } from './pages/ResolvePage'
import { ResolutionPage } from './pages/ResolutionPage'
import { CasesPage, HistoryPage } from './pages/CasesPage'
import { AdminPage } from './pages/AdminPage'

export default function App() {
  return (
    <BrowserRouter>
      <a className="skip" href="#content">
        Skip to content
      </a>
      <header className="top">
        <div className="shell topinner">
          <Link className="brand" to="/">
            <img className="mark" src="/favicon.svg" width="30" height="30" alt="" />
            Resolve<b>AI</b>
          </Link>
          <div className="navsplit" />
          <span className="workspace">Lab workspace</span>
          <nav aria-label="Student navigation">
            <NavLink end to="/">
              <ScanLine />
              Diagnose
            </NavLink>
            <NavLink to="/issues">
              <ClipboardList />
              My issues
            </NavLink>
            <NavLink to="/cases">
              <BookOpen />
              Lab fixes
            </NavLink>
          </nav>
          <NavLink className="reviewlink" to="/admin">
            <ShieldCheck size={16} />
            TA desk
          </NavLink>
        </div>
      </header>
      <main className="shell main" id="content">
        <Routes>
          <Route path="/" element={<ResolvePage />} />
          <Route path="/issues" element={<HistoryPage />} />
          <Route path="/resolve/:id" element={<ResolutionPage />} />
          <Route path="/cases" element={<CasesPage />} />
          <Route path="/admin/*" element={<AdminPage />} />
          <Route
            path="*"
            element={
              <div className="panel">
                <h1>Page not found</h1>
                <Link to="/">Return to Diagnose</Link>
              </div>
            }
          />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
