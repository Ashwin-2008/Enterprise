import { useState } from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { Home, Map, PieChart, Target, BookOpen, Users, Award, Bell, Search, Menu, Bot, BarChart3 } from 'lucide-react';
import { Avatar, Input } from '../../components';
import { useThemeStore } from '../../store/themeStore';
import styles from './DashboardLayout.module.css';

const navItems = [
  { name: 'Dashboard', path: '/app/dashboard', icon: <Home size={20} /> },
  { name: 'Roadmap', path: '/app/roadmap', icon: <Map size={20} /> },
  { name: 'Gap Report', path: '/app/gap-report', icon: <PieChart size={20} /> },
  { name: 'Resume Builder', path: '/app/resume-builder', icon: <BookOpen size={20} /> },
  { name: 'Prep Loop', path: '/app/preploop', icon: <Target size={20} /> },
  { name: 'Resources', path: '/app/resources', icon: <BookOpen size={20} /> },
  { name: 'Community', path: '/app/community', icon: <Users size={20} /> },
  { name: 'Challenges', path: '/app/challenges', icon: <Target size={20} /> },
  { name: 'Career Coach', path: '/app/coach', icon: <Bot size={20} /> },
  { name: 'Analytics', path: '/app/analytics', icon: <BarChart3 size={20} /> },
  { name: 'Certificates', path: '/app/certificates', icon: <Award size={20} /> },
];

export function DashboardLayout() {
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const location = useLocation();
  const { theme, toggleTheme } = useThemeStore();

  return (
    <div className={styles.layout}>
      <aside className={`${styles.sidebar} ${isSidebarOpen ? '' : styles.sidebarClosed}`}>
        <div className={styles.sidebarHeader}>
          <div className={styles.logo}>Arivium</div>
        </div>
        <nav className={styles.navMenu}>
          {navItems.map(item => (
            <Link 
              key={item.path} 
              to={item.path} 
              className={`${styles.navItem} ${location.pathname.startsWith(item.path) ? styles.active : ''}`}
            >
              <span className={styles.navIcon}>{item.icon}</span>
              {isSidebarOpen && <span className={styles.navText}>{item.name}</span>}
            </Link>
          ))}
        </nav>
        <div className={styles.sidebarFooter}>
          <Link to="/app/profile" className={styles.userProfile}>
            <Avatar fallback="JD" size="sm" />
            {isSidebarOpen && (
              <div className={styles.userInfo}>
                <div className={styles.userName}>John Doe</div>
                <div className={styles.userRole}>Frontend Dev</div>
              </div>
            )}
          </Link>
        </div>
      </aside>

      <div className={styles.mainContent}>
        <header className={styles.topbar}>
          <div className={styles.searchBar}>
            <button className={styles.actionBtn} onClick={() => setIsSidebarOpen(!isSidebarOpen)} style={{ marginRight: 'var(--space-4)', border: 'none' }}>
              <Menu size={20} />
            </button>
            <Input 
              placeholder="Search anything..." 
              leftIcon={<Search size={16} />}
              style={{ width: '300px', backgroundColor: 'var(--color-bg-base)' }}
            />
          </div>
          <div className={styles.topbarActions}>
            <button className={styles.actionBtn} onClick={toggleTheme} aria-label="Toggle Theme">
              {theme === 'dark' ? '☀️' : '🌙'}
            </button>
            <button className={styles.actionBtn}>
              <Bell size={20} />
            </button>
            <Avatar fallback="JD" size="sm" />
          </div>
        </header>

        <main className={styles.contentArea}>
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 15 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -15 }}
              transition={{ duration: 0.3, ease: "easeOut" }}
              style={{ height: '100%' }}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}
