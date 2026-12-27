import { useRef, useState } from 'react';
import { sendContactMessage } from '../services/api';
import { Mail, MapPin, Send, CheckCircle } from 'lucide-react';

export const Contact = () => {
  const [formData, setFormData] = useState({ name: '', email: '', subject: '', message: '' });
  const [status, setStatus] = useState({ loading: false, success: false, error: null });
  const [errors, setErrors] = useState({});
  const submittingRef = useRef(false);

  const validateForm = () => {
    const nextErrors = {};
    if (formData.name.trim().length < 2) nextErrors.name = 'Please enter your full name.';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(formData.email.trim())) {
      nextErrors.email = 'Please enter a valid email address.';
    }
    if (formData.subject.trim().length < 2) nextErrors.subject = 'Please enter a subject.';
    if (formData.message.trim().length < 10) {
      nextErrors.message = 'Please enter a message of at least 10 characters.';
    }
    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (submittingRef.current || !validateForm()) return;
    submittingRef.current = true;
    setStatus({ loading: true, success: false, error: null });
    try {
      await sendContactMessage(formData);
      setStatus({ loading: false, success: true, error: null });
      setFormData({ name: '', email: '', subject: '', message: '' });
    } catch (error) {
      const message = error.response?.data?.detail;
      setStatus({
        loading: false,
        success: false,
        error: typeof message === 'string'
          ? message
          : "Unable to send your message right now. Please try again.",
      });
    } finally {
      submittingRef.current = false;
    }
  };

  const handleChange = (field) => (e) => {
    setFormData({ ...formData, [field]: e.target.value });
    setErrors({ ...errors, [field]: undefined });
    if (status.success || status.error) {
      setStatus({ loading: false, success: false, error: null });
    }
  };

  return (
    <section id="contact" className="py-16 md:py-24 relative bg-[#faf9f7]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 md:gap-12 items-start">
          
          <div className="lg:col-span-5">
            <h3 className="text-3xl md:text-5xl font-bold text-[#B95712] mb-6">Let's Build Something Together</h3>
            <p className="text-gray-600 mb-8 leading-relaxed">
              Have an enterprise concept, AI integration requirement, or engineering role? Feel free to reach out directly.
            </p>

            <div className="space-y-6">
              <div className="flex items-center gap-4 rounded-2xl">
                <div className="p-3 rounded-xl bg-[#e4e5e6] text-red-400">
                  <Mail size={22} />
                </div>
                <div>
                  <div className="text-s text-red-500 font-bold">Email</div>
                  <div className="text-gray-600 font-medium">danish.sab05@gmail.com</div>
                </div>
              </div>

              <div className="flex items-center gap-4">
                <div className="p-3 rounded-xl bg-[#e4e5e6] text-red-400">
                  <MapPin size={22} />
                </div>
                <div>
                  <div className="text-s text-red-500 font-bold">Location</div>
                  <div className="text-gray-600 font-medium">New Delhi, India (Available on site and Remote)</div>
                </div>
              </div>
            </div>
          </div>

          <div className="lg:col-span-7">
            <form onSubmit={handleSubmit} className="bg-white p-5 sm:p-8 rounded-2xl space-y-6">
              {status.success && (
                <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 flex items-center gap-3">
                  <CheckCircle size={20} />
                  Message sent successfully! I'll get back to you soon.
                </div>
              )}

              {status.error && (
                <div role="alert" className="p-4 rounded-xl bg-red-500/10 border border-red-500/30 text-red-600">
                  {status.error}
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                <div>
                  <label className="block text-s font-medium text-[#B95712] mb-2">NAME</label>
                  <input
                    type="text"
                    required
                    minLength={2}
                    maxLength={100}
                    value={formData.name}
                    onChange={handleChange('name')}
                    aria-invalid={Boolean(errors.name)}
                    aria-describedby={errors.name ? 'name-error' : undefined}
                    className="w-full px-4 py-3 rounded-xl bg-[#e4e5e6] text-black focus:outline-none focus:border-cyan-500 transition-colors"
                    placeholder="Enter Your Name"
                  />
                  {errors.name && <p id="name-error" className="mt-2 text-sm text-red-600">{errors.name}</p>}
                </div>
                <div>
                  <label className="block text-s font-medium text-[#B95712] mb-2">EMAIL</label>
                  <input
                    type="email"
                    required
                    maxLength={254}
                    value={formData.email}
                    onChange={handleChange('email')}
                    aria-invalid={Boolean(errors.email)}
                    aria-describedby={errors.email ? 'email-error' : undefined}
                    className="w-full px-4 py-3 rounded-xl bg-[#e4e5e6] text-black focus:outline-none focus:border-cyan-500 transition-colors"
                    placeholder="email@.com"
                  />
                  {errors.email && <p id="email-error" className="mt-2 text-sm text-red-600">{errors.email}</p>}
                </div>
              </div>

              <div>
                <label className="block text-s font-medium text-[#B95712] mb-2">SUBJECT</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  maxLength={200}
                  value={formData.subject}
                  onChange={handleChange('subject')}
                  aria-invalid={Boolean(errors.subject)}
                  aria-describedby={errors.subject ? 'subject-error' : undefined}
                  className="w-full px-4 py-3 rounded-xl bg-[#e4e5e6] text-gray-600 focus:outline-none focus:border-cyan-500 transition-colors"
                  placeholder="System Architecture Consultation"
                />
                {errors.subject && <p id="subject-error" className="mt-2 text-sm text-red-600">{errors.subject}</p>}
              </div>

              <div>
                <label className="block text-s font-medium text-[#B95712] mb-2">MESSAGE</label>
                <textarea
                  rows={5}
                  required
                  minLength={10}
                  maxLength={5000}
                  value={formData.message}
                  onChange={handleChange('message')}
                  aria-invalid={Boolean(errors.message)}
                  aria-describedby={errors.message ? 'message-error' : undefined}
                  className="w-full px-4 py-3 rounded-xl bg-[#e4e5e6] text-gray-600 focus:outline-none focus:border-cyan-500 transition-colors resize-none"
                  placeholder="Outline your project scope or opportunity..."
                />
                {errors.message && <p id="message-error" className="mt-2 text-sm text-red-600">{errors.message}</p>}
              </div>

              <button
                type="submit"
                disabled={status.loading}
                className="w-full py-4 rounded-xl bg-linear-to-r from-[#ff8493] to-[#ffce9f] text-white font-bold flex items-center justify-center gap-2 hover:shadow-glow-cyan transition-all duration-300 disabled:opacity-50"
              >
                {status.loading ? 'Sending...' : 'Send Message'}
                <Send size={18} />
              </button>
            </form>
          </div>

        </div>
      </div>
    </section>
  );
};
