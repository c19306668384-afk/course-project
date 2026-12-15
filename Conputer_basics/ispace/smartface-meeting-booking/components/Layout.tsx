import React from 'react';
import { Home, UserCircle, ScanFace, Shield, LogOut, Menu, ChevronRight, CalendarClock } from 'lucide-react';

interface LayoutProps {
  children: React.ReactNode;
  activeTab: string;
  onTabChange: (tab: string) => void;
  showNav?: boolean;
  userRole?: 'student' | 'teacher' | 'admin' | 'device';
  onLogout?: () => void;
  userName?: string;
}

const Layout: React.FC<LayoutProps> = ({ children, activeTab, onTabChange, showNav = true, userRole, onLogout, userName }) => {
  
  const navItems = [
    { id: 'home', label: '会议室预约', icon: Home },
    { id: 'my_bookings', label: '我的预约', icon: CalendarClock },
    { id: 'bookings', label: '用户信息', icon: UserCircle },
    { id: 'face', label: '面容 ID', icon: ScanFace },
  ];

  if (userRole === 'admin') {
    navItems.push({ id: 'admin', label: '控制中心', icon: Shield });
  }

  return (
    <div className="min-h-screen bg-[#F2F2F7] flex font-sans selection:bg-blue-100 selection:text-blue-600">
      {/* --- Sidebar (macOS / iPad Style) --- */}
      {showNav && userRole !== 'device' && (
        <aside className="fixed inset-y-0 left-0 w-72 bg-white/70 backdrop-blur-2xl border-r border-white/20 z-50 flex flex-col shadow-[1px_0_20px_rgba(0,0,0,0.02)] transition-all duration-300">
          
          {/* App Header */}
          <div className="h-20 flex items-center px-8">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 bg-gradient-to-tr from-blue-500 to-cyan-400 rounded-xl shadow-lg shadow-blue-500/30 flex items-center justify-center text-white">
                <ScanFace size={20} strokeWidth={2.5} />
              </div>
              <span className="font-semibold text-xl tracking-tight text-gray-900">智脸通</span>
            </div>
          </div>

          {/* Nav Links */}
          <nav className="flex-1 px-4 space-y-1 py-6">
            <div className="px-4 mb-2 text-xs font-semibold text-gray-400 uppercase tracking-wider">菜单</div>
            {navItems.map((item) => (
              <button
                key={item.id}
                onClick={() => onTabChange(item.id)}
                className={`w-full flex items-center px-4 py-3.5 rounded-2xl text-[15px] font-medium transition-all duration-200 group relative overflow-hidden ${
                  activeTab === item.id
                    ? 'bg-white text-blue-600 shadow-sm'
                    : 'text-gray-500 hover:bg-white/50 hover:text-gray-900'
                }`}
              >
                <item.icon 
                  size={20} 
                  className={`mr-3 transition-colors ${activeTab === item.id ? 'text-blue-500' : 'text-gray-400 group-hover:text-gray-600'}`} 
                  strokeWidth={activeTab === item.id ? 2.5 : 2}
                />
                {item.label}
                {activeTab === item.id && (
                  <ChevronRight size={14} className="ml-auto text-blue-400" strokeWidth={3} />
                )}
              </button>
            ))}
          </nav>

          {/* User Profile */}
          <div className="p-4 border-t border-gray-100/50">
            <div className="bg-white/50 backdrop-blur-sm p-3 rounded-2xl flex items-center justify-between group hover:bg-white transition-colors">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center text-gray-500 font-bold text-sm">
                  {userName ? userName[0] : 'U'}
                </div>
                <div className="flex flex-col">
                   <span className="text-sm font-semibold text-gray-900">{userName || 'User'}</span>
                   <span className="text-xs text-gray-500">已登录</span>
                </div>
              </div>
              <button 
                onClick={onLogout}
                className="p-2 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-xl transition-all"
                title="退出"
              >
                <LogOut size={18} />
              </button>
            </div>
          </div>
        </aside>
      )}

      {/* --- Main Content Area --- */}
      <main className={`flex-1 min-h-screen relative transition-all duration-300 ${showNav && userRole !== 'device' ? 'pl-72' : ''}`}>
        {/* Background Gradients for Subtle Atmosphere */}
        <div className="fixed top-0 left-0 w-full h-96 bg-gradient-to-b from-blue-50/50 to-transparent pointer-events-none -z-10" />
        <div className="fixed top-[-10%] right-[-5%] w-[500px] h-[500px] bg-purple-200/20 rounded-full blur-[100px] pointer-events-none -z-10" />
        <div className="fixed bottom-[-10%] left-[-5%] w-[500px] h-[500px] bg-blue-200/20 rounded-full blur-[100px] pointer-events-none -z-10" />

        <div className="max-w-7xl mx-auto px-8 py-10">
          {children}
        </div>
      </main>
    </div>
  );
};

export default Layout;