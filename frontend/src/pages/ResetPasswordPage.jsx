import React, { useState, useEffect } from 'react';
import { IconShield } from '../components/Icons';

export default function ResetPasswordPage({ setActivePage }) {
  const [step, setStep] = useState('request'); // 'request' | 'reset' | 'done'
  const [email, setEmail] = useState('');
  const [token, setToken] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [infoMessage, setInfoMessage] = useState(null);
  const [error, setError] = useState(null);

  // URL query parametresinde ?token=... varsa doğrudan 2. adıma geç
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const urlToken = params.get('token');
    if (urlToken) {
      setToken(urlToken);
      setStep('reset');
    }
  }, []);

  const handleRequestReset = async (e) => {
    e.preventDefault();
    setError(null);
    setInfoMessage(null);
    setSubmitting(true);

    try {
      const res = await fetch('http://127.0.0.1:8000/api/auth/forgot-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: email.trim().toLowerCase() })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Parola sıfırlama talebi gönderilemedi.');
      }

      setInfoMessage(
        data.detail
          ? `${data.message} (${data.detail})`
          : data.message
      );
      setStep('reset');
    } catch (err) {
      setError(err.message || 'İstek sırasında bir hata oluştu.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleConfirmReset = async (e) => {
    e.preventDefault();
    setError(null);

    if (newPassword.length < 6) {
      setError('Yeni parola en az 6 karakterden oluşmalıdır.');
      return;
    }

    if (newPassword !== confirmPassword) {
      setError('Girdiğiniz yeni parolalar birbiriyle eşleşmiyor.');
      return;
    }

    setSubmitting(true);
    try {
      const res = await fetch('http://127.0.0.1:8000/api/auth/reset-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          token: token.trim(),
          new_password: newPassword
        })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.detail || 'Parola güncellenemedi.');
      }

      setInfoMessage(data.message || 'Parolanız başarıyla güncellendi.');
      setStep('done');
    } catch (err) {
      setError(err.message || 'Parola sıfırlama başarısız oldu.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="w-full min-h-[85vh] py-16 flex items-center justify-center px-4 sm:px-6 lg:px-8 bg-[#FAF9F6]">
      <div className="max-w-md w-full border border-[#E2DFD7] bg-white p-8 sm:p-10 rounded-sm">
        {/* Üst Editoryal Başlık */}
        <div className="mb-6 pb-4 border-b border-[#E2DFD7]">
          <div className="flex items-center space-x-2 mb-2">
            <span className="w-2 h-2 bg-[#7C1D26]" />
            <span className="font-mono text-[11px] uppercase tracking-wider text-[#7C1D26] font-semibold">
              Hesap Güvenliği &bull; Parola Sıfırlama
            </span>
          </div>
          <h1 className="font-serif text-2xl sm:text-3xl font-bold text-[#161616] tracking-tight">
            {step === 'request' && 'Parola Sıfırlama Talebi'}
            {step === 'reset' && 'Yeni Parola Belirleyin'}
            {step === 'done' && 'Parolanız Güncellendi'}
          </h1>
          <p className="text-xs text-[#5A5854] mt-1 leading-relaxed">
            {step === 'request' &&
              'Kayıtlı e-posta adresinizi girin; tek kullanımlık sıfırlama kodu ve bağlantısı Mailtrap üzerinden iletilecektir.'}
            {step === 'reset' &&
              'E-postanızdaki tek kullanımlık sıfırlama kodunu ve yeni parolanızı aşağıya giriniz.'}
            {step === 'done' &&
              'Hesabınız için yeni parola tanımlandı. Giriş portaline dönerek oturum açabilirsiniz.'}
          </p>
        </div>

        {/* Adım Geçiş Şeridi */}
        {step !== 'done' && (
          <div className="grid grid-cols-2 gap-2 mb-6">
            <button
              type="button"
              onClick={() => {
                setError(null);
                setStep('request');
              }}
              className={`py-1.5 text-[11px] font-mono uppercase tracking-wider border rounded-sm transition-colors ${
                step === 'request'
                  ? 'bg-[#0F2942] text-white border-[#0F2942]'
                  : 'bg-[#F2F0EA] text-[#5A5854] border-[#E2DFD7]'
              }`}
            >
              1. Kod Talep Et
            </button>
            <button
              type="button"
              onClick={() => {
                setError(null);
                setStep('reset');
              }}
              className={`py-1.5 text-[11px] font-mono uppercase tracking-wider border rounded-sm transition-colors ${
                step === 'reset'
                  ? 'bg-[#0F2942] text-white border-[#0F2942]'
                  : 'bg-[#F2F0EA] text-[#5A5854] border-[#E2DFD7]'
              }`}
            >
              2. Kodu Uygula
            </button>
          </div>
        )}

        {error && (
          <div className="mb-5 p-3 bg-[#7C1D26]/10 border border-[#7C1D26]/20 text-[#7C1D26] text-xs font-mono">
            {error}
          </div>
        )}

        {infoMessage && (
          <div className="mb-5 p-3 bg-[#1E4D2B]/10 border border-[#1E4D2B]/20 text-[#1E4D2B] text-xs font-mono leading-relaxed">
            {infoMessage}
          </div>
        )}

        {/* ADIM 1: E-posta ile Sıfırlama Talebi */}
        {step === 'request' && (
          <form onSubmit={handleRequestReset} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#161616] mb-1">
                Kayıtlı E-posta Adresi *
              </label>
              <input
                type="email"
                required
                placeholder="Örn: ahmet@alumni.istanbul.edu.tr"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 bg-white border border-[#E2DFD7] text-xs sm:text-sm text-[#161616] placeholder-[#5A5854] focus:outline-none focus:border-[#0F2942] rounded-sm font-mono"
              />
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2.5 bg-[#0F2942] hover:bg-[#183856] text-white text-xs font-semibold uppercase tracking-wider rounded-sm transition-colors disabled:opacity-60"
              >
                {submitting ? 'E-posta Gönderiliyor...' : 'Sıfırlama Bağlantısı Gönder'}
              </button>
            </div>
          </form>
        )}

        {/* ADIM 2: Token ve Yeni Parola */}
        {step === 'reset' && (
          <form onSubmit={handleConfirmReset} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-[#161616] mb-1">
                E-postadaki Sıfırlama Kodu (Token) *
              </label>
              <input
                type="text"
                required
                placeholder="Mailtrap gelen kutusundaki kodu yapıştırın"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                className="w-full px-3 py-2 bg-white border border-[#E2DFD7] text-xs sm:text-sm text-[#161616] placeholder-[#5A5854] focus:outline-none focus:border-[#0F2942] rounded-sm font-mono"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#161616] mb-1">
                Yeni Parola (En az 6 karakter) *
              </label>
              <input
                type="password"
                required
                minLength={6}
                placeholder="••••••••"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full px-3 py-2 bg-white border border-[#E2DFD7] text-xs sm:text-sm text-[#161616] focus:outline-none focus:border-[#0F2942] rounded-sm font-mono"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-[#161616] mb-1">
                Yeni Parola Tekrarı *
              </label>
              <input
                type="password"
                required
                minLength={6}
                placeholder="••••••••"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full px-3 py-2 bg-white border border-[#E2DFD7] text-xs sm:text-sm text-[#161616] focus:outline-none focus:border-[#0F2942] rounded-sm font-mono"
              />
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={submitting}
                className="w-full py-2.5 bg-[#0F2942] hover:bg-[#183856] text-white text-xs font-semibold uppercase tracking-wider rounded-sm transition-colors disabled:opacity-60"
              >
                {submitting ? 'Parola Güncelleniyor...' : 'Yeni Parolayı Kaydet'}
              </button>
            </div>
          </form>
        )}

        {/* ADIM 3: Tamamlandı */}
        {step === 'done' && (
          <div className="space-y-4">
            <div className="p-4 bg-[#F2F0EA] border border-[#E2DFD7] rounded-sm flex items-start space-x-3">
              <IconShield className="w-4 h-4 text-[#0F2942] mt-0.5 shrink-0" />
              <p className="text-xs text-[#161616] leading-relaxed">
                Güvenliğiniz için eski sıfırlama kodu tek kullanımlık olarak kapatılmıştır.
              </p>
            </div>
            <button
              type="button"
              onClick={() => setActivePage('login')}
              className="w-full py-2.5 bg-[#0F2942] hover:bg-[#183856] text-white text-xs font-semibold uppercase tracking-wider rounded-sm transition-colors"
            >
              Giriş Ekranına Dön &rarr;
            </button>
          </div>
        )}

        <div className="mt-6 pt-4 border-t border-[#E2DFD7] text-center text-xs text-[#5A5854]">
          Parolanızı hatırladınız mı?{' '}
          <button
            onClick={() => setActivePage('login')}
            className="text-[#0F2942] font-semibold hover:underline"
          >
            Giriş Yapınız &rarr;
          </button>
        </div>
      </div>
    </div>
  );
}
