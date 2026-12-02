import React, { useState, useEffect, useCallback } from 'react';
import { IconShield, IconUsers, IconBriefcase, IconBell, IconCheck, IconX } from '../components/Icons';

export default function AdminPage({ token, currentUser, setActivePage }) {
  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [announcements, setAnnouncements] = useState([]);
  const [servicesStatus, setServicesStatus] = useState(null);
  const [activeTab, setActiveTab] = useState('users'); // 'users', 'jobs', 'announcements', 'services'
  const [loading, setLoading] = useState(true);
  const [actionMessage, setActionMessage] = useState(null);
  const [error, setError] = useState(null);

  // Mailtrap Test Formu State'leri
  const [mailForm, setMailForm] = useState({
    to_email: currentUser?.email || 'test@alumni.istanbul.edu.tr',
    subject: 'İstanbul Üniversitesi Mezun Platformu — Mailtrap Test İletisi',
    message: 'Yönetici paneli üzerinden gönderilen SMTP bağlantı doğrulama e-postasıdır.'
  });
  const [sendingMail, setSendingMail] = useState(false);
  const [mailResult, setMailResult] = useState(null);
  const [mailError, setMailError] = useState(null);

  // QR Dış Servis Testi State'leri
  const [testingQr, setTestingQr] = useState(false);
  const [qrTestResult, setQrTestResult] = useState(null);

  const showNotification = (msg) => {
    setActionMessage(msg);
    setTimeout(() => setActionMessage(null), 3000);
  };

  const fetchAdminData = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    try {
      const headers = { 'Authorization': `Bearer ${token}` };

      // 1. İstatistikler
      const statsRes = await fetch('http://127.0.0.1:8000/api/admin/stats', { headers });
      if (statsRes.ok) setStats(await statsRes.json());

      // 2. Kullanıcılar
      const usersRes = await fetch('http://127.0.0.1:8000/api/admin/users', { headers });
      if (usersRes.ok) setUsers(await usersRes.json());

      // 3. İlanlar
      const jobsRes = await fetch('http://127.0.0.1:8000/jobs/', { headers });
      if (jobsRes.ok) setJobs(await jobsRes.json());

      // 4. Duyurular
      const annRes = await fetch('http://127.0.0.1:8000/announcements/', { headers });
      if (annRes.ok) setAnnouncements(await annRes.json());

      // 5. Dış Servisler Durumu
      const svcRes = await fetch('http://127.0.0.1:8000/api/admin/services/status', { headers });
      if (svcRes.ok) setServicesStatus(await svcRes.json());
    } catch (err) {
      setError('Veriler yüklenirken bir hata oluştu.');
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (currentUser?.email) {
      setMailForm((prev) => ({
        ...prev,
        to_email: prev.to_email || currentUser.email
      }));
    }
  }, [currentUser]);

  useEffect(() => {
    fetchAdminData();
  }, [fetchAdminData]);

  // Rol Değiştirme
  const handleRoleChange = async (userId, newRole) => {
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/admin/users/${userId}/role`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({ role: newRole })
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Rol güncellenemedi.');
      showNotification(`Kullanıcı rolü başarıyla "${newRole}" yapıldı.`);
      fetchAdminData();
    } catch (err) {
      alert(err.message);
    }
  };

  // Aktif/Pasif Durumu Değiştirme
  const handleStatusToggle = async (userId) => {
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/admin/users/${userId}/status`, {
        method: 'PUT',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Durum değiştirilemedi.');
      showNotification('Kullanıcı hesap durumu güncellendi.');
      fetchAdminData();
    } catch (err) {
      alert(err.message);
    }
  };

  // Kullanıcı Silme
  const handleDeleteUser = async (userId, userName) => {
    if (!window.confirm(`"${userName}" isimli kullanıcıyı sistemden kalıcı olarak silmek istediğinize emin misiniz?`)) return;
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/admin/users/${userId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!res.ok) {
        const data = await res.json();
        throw new Error(data.detail || 'Kullanıcı silinemedi.');
      }
      showNotification('Kullanıcı kaydı başarıyla silindi.');
      fetchAdminData();
    } catch (err) {
      alert(err.message);
    }
  };

  // İlan Silme
  const handleDeleteJob = async (jobId) => {
    if (!window.confirm('Bu iş ilanını sistemden kaldırmak istediğinize emin misiniz?')) return;
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/admin/jobs/${jobId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!res.ok) throw new Error('İlan kaldırılamadı.');
      showNotification('İş ilanı kaldırıldı.');
      fetchAdminData();
    } catch (err) {
      alert(err.message);
    }
  };

  // Duyuru Silme
  const handleDeleteAnnouncement = async (annId) => {
    if (!window.confirm('Bu duyuruyu bültenden kaldırmak istediğinize emin misiniz?')) return;
    try {
      const res = await fetch(`http://127.0.0.1:8000/api/admin/announcements/${annId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (!res.ok) throw new Error('Duyuru silinemedi.');
      showNotification('Duyuru bültenden kaldırıldı.');
      fetchAdminData();
    } catch (err) {
      alert(err.message);
    }
  };

  // Mailtrap Test E-postası Gönderimi
  const handleSendTestMail = async (e) => {
    e.preventDefault();
    setSendingMail(true);
    setMailResult(null);
    setMailError(null);
    try {
      const res = await fetch('http://127.0.0.1:8000/api/admin/mail/test', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(mailForm)
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Test e-postası gönderilemedi.');
      }
      setMailResult(data);
      showNotification('Test e-postası gönderim isteği tamamlandı.');
    } catch (err) {
      setMailError(err.message || 'Mail gönderimi sırasında hata oluştu.');
    } finally {
      setSendingMail(false);
    }
  };

  // İkinci Dış Servis: QR API Bağlantı Testi
  const handleTestQrService = async () => {
    setTestingQr(true);
    setQrTestResult(null);
    try {
      const res = await fetch('http://127.0.0.1:8000/api/admin/qr/test', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'QR servisi test edilemedi.');
      setQrTestResult(data);
      showNotification('Harici QR servisi yanıt verdi.');
    } catch (err) {
      alert(err.message);
    } finally {
      setTestingQr(false);
    }
  };

  if (!currentUser || currentUser.role !== 'admin') {
    return (
      <div className="w-full min-h-[70vh] py-20 flex items-center justify-center px-4 bg-[#FAF9F6]">
        <div className="max-w-md w-full border border-[#E2DFD7] bg-white p-8 text-center rounded-sm">
          <div className="w-10 h-10 border border-[#7C1D26] bg-[#7C1D26]/10 text-[#7C1D26] flex items-center justify-center mx-auto mb-4 rounded-sm">
            <IconShield className="w-5 h-5" />
          </div>
          <h2 className="font-serif text-xl font-bold text-[#161616] mb-2">Yetkisiz Erişim</h2>
          <p className="text-xs text-[#5A5854] mb-6">
            Bu alana yalnızca yetkili sistem yöneticileri (Admin) erişebilir. Lütfen yetkili bir hesapla giriş yapınız.
          </p>
          <button
            onClick={() => setActivePage('login')}
            className="px-4 py-2 bg-[#0F2942] text-white text-xs font-semibold rounded-sm"
          >
            Yönetici Girişi Yap
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="w-full pt-10 pb-20 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      {/* Üst Editoryal Başlık */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-end gap-6 mb-8 pb-6 border-b border-[#E2DFD7]">
        <div>
          <div className="flex items-center space-x-2 mb-1.5">
            <span className="w-2 h-2 bg-[#7C1D26]" />
            <span className="font-mono text-[11px] uppercase tracking-wider text-[#7C1D26] font-semibold">
              Rektörlük Koordinatörlüğü &bull; Yönetici Paneli
            </span>
          </div>
          <h1 className="font-serif text-3xl sm:text-4xl font-bold text-[#161616] tracking-tight">
            Sistem Denetim ve Yönetim Masası
          </h1>
          <p className="text-xs sm:text-sm text-[#5A5854] mt-1">
            Yetkili Yönetici: <span className="font-semibold text-[#161616]">{currentUser.name}</span> &bull; {currentUser.email}
          </p>
        </div>

        <div className="flex items-center space-x-2">
          <button
            onClick={fetchAdminData}
            className="px-3.5 py-1.5 bg-white border border-[#E2DFD7] hover:bg-[#F2F0EA] text-[#161616] text-xs font-semibold rounded-sm transition-colors"
          >
            Verileri Yenile
          </button>
        </div>
      </div>

      {actionMessage && (
        <div className="mb-6 p-3 bg-[#1E4D2B]/10 border border-[#1E4D2B]/20 text-[#1E4D2B] text-xs font-mono flex items-center space-x-2">
          <span>✓</span>
          <span>{actionMessage}</span>
        </div>
      )}

      {/* İstatistik Metrikleri Kartları */}
      {stats && (
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 mb-8">
          <div className="bg-white border border-[#E2DFD7] p-3.5 rounded-sm">
            <div className="font-mono text-xl font-bold text-[#0F2942]">{stats.total_users}</div>
            <div className="text-[11px] text-[#5A5854] uppercase tracking-wider font-semibold mt-0.5">Toplam Kayıt</div>
          </div>
          <div className="bg-white border border-[#E2DFD7] p-3.5 rounded-sm">
            <div className="font-mono text-xl font-bold text-[#0F2942]">{stats.total_alumni}</div>
            <div className="text-[11px] text-[#5A5854] uppercase tracking-wider font-semibold mt-0.5">Mezun</div>
          </div>
          <div className="bg-white border border-[#E2DFD7] p-3.5 rounded-sm">
            <div className="font-mono text-xl font-bold text-[#5A5854]">{stats.total_students}</div>
            <div className="text-[11px] text-[#5A5854] uppercase tracking-wider font-semibold mt-0.5">Öğrenci</div>
          </div>
          <div className="bg-white border border-[#E2DFD7] p-3.5 rounded-sm">
            <div className="font-mono text-xl font-bold text-[#7C1D26]">{stats.total_admins}</div>
            <div className="text-[11px] text-[#5A5854] uppercase tracking-wider font-semibold mt-0.5">Yönetici</div>
          </div>
          <div className="bg-white border border-[#E2DFD7] p-3.5 rounded-sm">
            <div className="font-mono text-xl font-bold text-[#0F2942]">{stats.total_jobs}</div>
            <div className="text-[11px] text-[#5A5854] uppercase tracking-wider font-semibold mt-0.5">Aktif İlan</div>
          </div>
          <div className="bg-white border border-[#E2DFD7] p-3.5 rounded-sm">
            <div className="font-mono text-xl font-bold text-[#161616]">{stats.total_applications}</div>
            <div className="text-[11px] text-[#5A5854] uppercase tracking-wider font-semibold mt-0.5">Başvuru</div>
          </div>
        </div>
      )}

      {/* Sekmeler */}
      <div className="flex border-b border-[#E2DFD7] mb-6 space-x-6 text-xs font-semibold uppercase tracking-wider">
        <button
          onClick={() => setActiveTab('users')}
          className={`pb-2.5 transition-colors ${
            activeTab === 'users'
              ? 'text-[#0F2942] border-b-2 border-[#0F2942] font-bold'
              : 'text-[#5A5854] hover:text-[#161616]'
          }`}
        >
          Kullanıcı ve Rol Yönetimi ({users.length})
        </button>
        <button
          onClick={() => setActiveTab('jobs')}
          className={`pb-2.5 transition-colors ${
            activeTab === 'jobs'
              ? 'text-[#0F2942] border-b-2 border-[#0F2942] font-bold'
              : 'text-[#5A5854] hover:text-[#161616]'
          }`}
        >
          Kariyer İlanları Denetimi ({jobs.length})
        </button>
        <button
          onClick={() => setActiveTab('announcements')}
          className={`pb-2.5 transition-colors ${
            activeTab === 'announcements'
              ? 'text-[#0F2942] border-b-2 border-[#0F2942] font-bold'
              : 'text-[#5A5854] hover:text-[#161616]'
          }`}
        >
          Resmi Duyurular ({announcements.length})
        </button>
        <button
          onClick={() => setActiveTab('services')}
          className={`pb-2.5 transition-colors ${
            activeTab === 'services'
              ? 'text-[#7C1D26] border-b-2 border-[#7C1D26] font-bold'
              : 'text-[#5A5854] hover:text-[#161616]'
          }`}
        >
          Dış Servisler &amp; E-posta Testi
        </button>
      </div>

      {/* 1. SEKME: KULLANICILAR VE ROL YÖNETİMİ */}
      {activeTab === 'users' && (
        <div className="bg-white border border-[#E2DFD7] rounded-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-[#E2DFD7] bg-[#F2F0EA] text-[#161616] font-serif font-bold">
                  <th className="py-3 px-4 font-mono">Sicil ID</th>
                  <th className="py-3 px-4">Ad Soyad</th>
                  <th className="py-3 px-4">E-posta</th>
                  <th className="py-3 px-4">Fakülte / Bölüm</th>
                  <th className="py-3 px-4">Mevcut Rol</th>
                  <th className="py-3 px-4">Rol Değiştir</th>
                  <th className="py-3 px-4">Durum</th>
                  <th className="py-3 px-4 text-right">İşlem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E2DFD7] text-[#5A5854]">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-[#FAF9F6] transition-colors">
                    <td className="py-3 px-4 font-mono text-[#161616]">#{u.id}</td>
                    <td className="py-3 px-4 font-medium text-[#161616]">{u.name}</td>
                    <td className="py-3 px-4 font-mono text-[11px] text-[#5A5854]">{u.email || '-'}</td>
                    <td className="py-3 px-4">{u.department || '-'}</td>
                    <td className="py-3 px-4">
                      <span className={`font-mono text-[10px] uppercase px-2 py-0.5 border ${
                        u.role === 'admin'
                          ? 'bg-[#7C1D26]/10 text-[#7C1D26] border-[#7C1D26]/25 font-bold'
                          : u.role === 'alumni'
                          ? 'bg-[#0F2942]/10 text-[#0F2942] border-[#0F2942]/25 font-semibold'
                          : 'bg-[#F2F0EA] text-[#5A5854] border-[#E2DFD7]'
                      }`}>
                        {u.role}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      <select
                        value={u.role}
                        onChange={(e) => handleRoleChange(u.id, e.target.value)}
                        disabled={u.id === currentUser.id}
                        className="px-2 py-1 bg-white border border-[#E2DFD7] text-xs text-[#161616] rounded-sm focus:outline-none focus:border-[#0F2942]"
                      >
                        <option value="admin">Admin</option>
                        <option value="alumni">Alumni (Mezun)</option>
                        <option value="student">Student (Öğrenci)</option>
                      </select>
                    </td>
                    <td className="py-3 px-4">
                      <button
                        onClick={() => handleStatusToggle(u.id)}
                        disabled={u.id === currentUser.id}
                        className={`font-mono text-[11px] px-2 py-0.5 border rounded-sm ${
                          u.is_active
                            ? 'bg-[#1E4D2B]/10 text-[#1E4D2B] border-[#1E4D2B]/20'
                            : 'bg-[#7C1D26]/10 text-[#7C1D26] border-[#7C1D26]/20'
                        }`}
                      >
                        {u.is_active ? 'Aktif' : 'Askıda'}
                      </button>
                    </td>
                    <td className="py-3 px-4 text-right">
                      {u.id !== currentUser.id && (
                        <button
                          onClick={() => handleDeleteUser(u.id, u.name)}
                          className="text-[#7C1D26] hover:underline font-medium text-xs"
                        >
                          Sil
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* 2. SEKME: İŞ İLANLARI DENETİMİ */}
      {activeTab === 'jobs' && (
        <div className="bg-white border border-[#E2DFD7] rounded-sm overflow-hidden">
          <div className="divide-y divide-[#E2DFD7]">
            {jobs.map((job) => (
              <div key={job.id} className="p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 hover:bg-[#FAF9F6]">
                <div>
                  <h4 className="font-serif text-sm font-bold text-[#161616]">{job.title}</h4>
                  <p className="text-xs text-[#5A5854] mt-0.5 line-clamp-1">{job.description}</p>
                  <span className="font-mono text-[10px] text-[#5A5854]">İlan ID #{job.id} &bull; Yazar Sicil #{job.author_id}</span>
                </div>
                <button
                  onClick={() => handleDeleteJob(job.id)}
                  className="px-3 py-1 bg-[#7C1D26]/10 hover:bg-[#7C1D26] hover:text-white border border-[#7C1D26]/30 text-[#7C1D26] text-xs font-semibold rounded-sm transition-colors"
                >
                  İlanı Yayından Kaldır
                </button>
              </div>
            ))}
            {jobs.length === 0 && (
              <div className="py-12 text-center text-xs text-[#5A5854]">Aktif iş ilanı bulunmamaktadır.</div>
            )}
          </div>
        </div>
      )}

      {/* 3. SEKME: RESMİ DUYURULAR DENETİMİ */}
      {activeTab === 'announcements' && (
        <div className="bg-white border border-[#E2DFD7] rounded-sm overflow-hidden">
          <div className="divide-y divide-[#E2DFD7]">
            {announcements.map((ann) => (
              <div key={ann.id} className="p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 hover:bg-[#FAF9F6]">
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="font-mono text-[10px] text-[#7C1D26] font-bold uppercase">{ann.category || 'Genel'}</span>
                    <span className="text-[11px] text-[#5A5854] font-mono">&bull; {ann.date || 'Tarih Belirtilmedi'}</span>
                  </div>
                  <h4 className="font-serif text-sm font-bold text-[#161616] mt-0.5">{ann.title}</h4>
                  <p className="text-xs text-[#5A5854] mt-0.5 line-clamp-1">{ann.content}</p>
                </div>
                <button
                  onClick={() => handleDeleteAnnouncement(ann.id)}
                  className="px-3 py-1 bg-[#7C1D26]/10 hover:bg-[#7C1D26] hover:text-white border border-[#7C1D26]/30 text-[#7C1D26] text-xs font-semibold rounded-sm transition-colors"
                >
                  Duyuruyu Sil
                </button>
              </div>
            ))}
            {announcements.length === 0 && (
              <div className="py-12 text-center text-xs text-[#5A5854]">Yayında duyuru bulunmamaktadır.</div>
            )}
          </div>
        </div>
      )}

      {/* 4. SEKME: DIŞ SERVİSLER & MAILTRAP TESTİ */}
      {activeTab === 'services' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          {/* Sol Kolon: Mailtrap Test Formu */}
          <div className="lg:col-span-7 bg-white border border-[#E2DFD7] p-6 sm:p-8 rounded-sm">
            <div className="pb-4 mb-6 border-b border-[#E2DFD7]">
              <div className="font-mono text-[11px] uppercase tracking-wider text-[#7C1D26] font-semibold mb-1">
                Out Service #1 &bull; Mailing (Mailtrap Sandbox SMTP)
              </div>
              <h3 className="font-serif text-xl font-bold text-[#161616]">
                E-posta Gönderim Testi
              </h3>
              <p className="text-xs text-[#5A5854] mt-1">
                [Controller] &rarr; MailService &rarr; MailtrapSMTPProvider hattı üzerinden canlı test iletisi gönderir.
              </p>
            </div>

            {mailError && (
              <div className="mb-4 p-3 bg-[#7C1D26]/10 border border-[#7C1D26]/25 text-[#7C1D26] text-xs font-mono">
                {mailError}
              </div>
            )}

            {mailResult && (
              <div className="mb-5 p-4 bg-[#FAF9F6] border border-[#0F2942]/30 rounded-sm text-xs space-y-1.5">
                <div className="flex items-center justify-between border-b border-[#E2DFD7] pb-2">
                  <span className="font-mono font-bold uppercase text-[#0F2942]">
                    Gönderim Raporu
                  </span>
                  <span className="font-mono text-[10px] px-2 py-0.5 border border-[#0F2942]/25 bg-[#0F2942]/10 text-[#0F2942] uppercase">
                    {mailResult.provider}
                  </span>
                </div>
                <p className="text-[#161616]">{mailResult.detail}</p>
                <div className="font-mono text-[11px] text-[#5A5854] pt-1">
                  Alıcı: {mailResult.to} &bull; Sunucu: {mailResult.host}:{mailResult.port}
                </div>
              </div>
            )}

            <form onSubmit={handleSendTestMail} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-[#161616] mb-1">
                  Alıcı E-posta Adresi *
                </label>
                <input
                  type="email"
                  required
                  value={mailForm.to_email}
                  onChange={(e) => setMailForm({ ...mailForm, to_email: e.target.value })}
                  className="w-full px-3 py-2 bg-white border border-[#E2DFD7] text-xs sm:text-sm text-[#161616] font-mono focus:outline-none focus:border-[#0F2942] rounded-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#161616] mb-1">
                  Konu Başlığı *
                </label>
                <input
                  type="text"
                  required
                  value={mailForm.subject}
                  onChange={(e) => setMailForm({ ...mailForm, subject: e.target.value })}
                  className="w-full px-3 py-2 bg-white border border-[#E2DFD7] text-xs sm:text-sm text-[#161616] focus:outline-none focus:border-[#0F2942] rounded-sm"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-[#161616] mb-1">
                  Test Mesaj İçeriği *
                </label>
                <textarea
                  rows={4}
                  required
                  value={mailForm.message}
                  onChange={(e) => setMailForm({ ...mailForm, message: e.target.value })}
                  className="w-full px-3 py-2 bg-white border border-[#E2DFD7] text-xs sm:text-sm text-[#161616] focus:outline-none focus:border-[#0F2942] rounded-sm"
                />
              </div>

              <div className="pt-2">
                <button
                  type="submit"
                  disabled={sendingMail}
                  className="px-5 py-2.5 bg-[#0F2942] hover:bg-[#183856] text-white text-xs font-semibold uppercase tracking-wider rounded-sm transition-colors disabled:opacity-60"
                >
                  {sendingMail ? 'Gönderiliyor...' : 'Mailtrap Test E-postası Gönder'}
                </button>
              </div>
            </form>
          </div>

          {/* Sağ Kolon: Servis Yapılandırma ve Sağlık Durumu */}
          <div className="lg:col-span-5 space-y-6">
            <div className="bg-[#F2F0EA] border border-[#E2DFD7] p-6 rounded-sm">
              <div className="flex items-center justify-between pb-3 mb-4 border-b border-[#E2DFD7]">
                <h4 className="font-serif text-base font-bold text-[#161616]">
                  Mailtrap SMTP Durumu
                </h4>
                <span className={`font-mono text-[10px] uppercase px-2 py-0.5 border ${
                  servicesStatus?.mailing?.configured
                    ? 'bg-[#1E4D2B]/10 text-[#1E4D2B] border-[#1E4D2B]/25 font-bold'
                    : 'bg-[#7C1D26]/10 text-[#7C1D26] border-[#7C1D26]/25 font-bold'
                }`}>
                  {servicesStatus?.mailing?.configured ? 'CANLI SANDBOX' : 'MOCK MOD'}
                </span>
              </div>

              <div className="space-y-2 text-xs text-[#5A5854]">
                <div>
                  <span className="font-semibold text-[#161616]">Aktif Provider:</span>{' '}
                  <span className="font-mono">{servicesStatus?.mailing?.provider || '-'}</span>
                </div>
                <div>
                  <span className="font-semibold text-[#161616]">SMTP Sunucusu:</span>{' '}
                  <span className="font-mono">
                    {servicesStatus?.mailing?.host || 'sandbox.smtp.mailtrap.io'}:
                    {servicesStatus?.mailing?.port || 2525}
                  </span>
                </div>
                <div>
                  <span className="font-semibold text-[#161616]">Gönderici:</span>{' '}
                  <span className="font-mono">{servicesStatus?.mailing?.from_email || '-'}</span>
                </div>
                <p className="pt-2 text-[11px] leading-relaxed border-t border-[#E2DFD7] mt-3">
                  {servicesStatus?.mailing?.message || 'Servis durumu okunuyor...'}
                </p>
              </div>
            </div>

            <div className="bg-white border border-[#E2DFD7] p-6 rounded-sm">
              <div className="flex items-center justify-between pb-3 mb-3 border-b border-[#E2DFD7]">
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-wider text-[#0F2942] font-semibold">
                    Out Service #2 &bull; QR Server API
                  </div>
                  <h4 className="font-serif text-base font-bold text-[#161616]">
                    Dijital Mensup Kartı QR Servisi
                  </h4>
                </div>
                <span className="font-mono text-[10px] uppercase px-2 py-0.5 border bg-[#1E4D2B]/10 text-[#1E4D2B] border-[#1E4D2B]/25 font-bold">
                  AKTİF
                </span>
              </div>

              <p className="text-xs text-[#5A5854] leading-relaxed mb-4">
                {servicesStatus?.digital_card_qr?.message || 'Harici QR API üzerinden doğrulanabilir mensup kartları üretir.'}
              </p>

              <button
                type="button"
                onClick={handleTestQrService}
                disabled={testingQr}
                className="px-4 py-2 bg-[#0F2942] hover:bg-[#183856] text-white text-xs font-semibold uppercase tracking-wider rounded-sm transition-colors disabled:opacity-60"
              >
                {testingQr ? 'QR Üretiliyor...' : 'Harici QR Servisini Test Et'}
              </button>

              {qrTestResult && (
                <div className="mt-4 p-3 bg-[#FAF9F6] border border-[#E2DFD7] rounded-sm flex items-center gap-4">
                  <img
                    src={qrTestResult.image_data_uri}
                    alt="Admin QR Test Çıktısı"
                    className="w-20 h-20 border border-[#E2DFD7] bg-white p-1"
                  />
                  <div className="text-[11px] font-mono text-[#5A5854] space-y-1">
                    <div className="text-[#161616] font-bold">Provider: {qrTestResult.provider}</div>
                    <div>Kaynak: {qrTestResult.source}</div>
                    <div>Erişim: {qrTestResult.reachable ? 'Sunucu Doğrudan Çekti' : 'URL Fallback'}</div>
                  </div>
                </div>
              )}
            </div>

            <div className="bg-white border border-[#E2DFD7] p-6 rounded-sm">
              <div className="font-mono text-[10px] uppercase tracking-wider text-[#0F2942] font-semibold mb-1">
                Mimari Katman Akışı
              </div>
              <div className="font-mono text-xs text-[#161616] p-3 bg-[#FAF9F6] border border-[#E2DFD7] rounded-sm">
                [ Controller ] &rarr; [ Service ] &rarr; [ Provider ]
              </div>
              <p className="text-[11px] text-[#5A5854] mt-3 leading-relaxed">
                Kayıt (Register), Parola Sıfırlama (Reset Password) ve Dijital Mensup Kartı (QR) işlemleri aynı katmanlı mimari üzerinden çalışır.
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
