import React, { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Share2, Trash2, Save, Loader2, UserRound } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { errorMessage, faceThumbUrl } from '../utils/api';
import PhotoGrid from '../components/PhotoGrid';
import PhotoModal from '../components/PhotoModal';
import ShareDialog from '../components/ShareDialog';

const PersonDetail = () => {
    const { id } = useParams();
    const navigate = useNavigate();
    const [person, setPerson] = useState(null);
    const [photos, setPhotos] = useState([]);
    const [form, setForm] = useState({ name: '', email: '', phone: '' });
    const [saving, setSaving] = useState(false);
    const [openPhoto, setOpenPhoto] = useState(null);
    const [sharing, setSharing] = useState(false);

    const load = useCallback(async () => {
        try {
            const { data } = await api.get(`/people/${id}`);
            setPerson(data.person);
            setPhotos(data.photos);
            setForm({ name: data.person.name, email: data.person.email || '', phone: data.person.phone || '' });
        } catch (err) {
            toast.error(errorMessage(err, 'Person not found'));
            navigate('/people');
        }
    }, [id, navigate]);

    useEffect(() => {
        load();
    }, [load]);

    const save = async () => {
        setSaving(true);
        try {
            const { data } = await api.patch(`/people/${id}`, form);
            toast.success(data.merged ? `Merged into ${data.person.name}` : 'Saved');
            if (data.person.id !== Number(id)) navigate(`/people/${data.person.id}`, { replace: true });
            else load();
        } catch (err) {
            toast.error(errorMessage(err));
        } finally {
            setSaving(false);
        }
    };

    const remove = async () => {
        if (!window.confirm(`Forget ${person.name}? Their photos are kept; the faces become unnamed.`)) return;
        try {
            await api.delete(`/people/${id}`);
            toast.success('Person removed');
            navigate('/people');
        } catch (err) {
            toast.error(errorMessage(err));
        }
    };

    if (!person) {
        return (
            <div className="flex justify-center py-20">
                <Loader2 className="animate-spin text-indigo-600" size={32} />
            </div>
        );
    }

    const dirty = form.name !== person.name || form.email !== (person.email || '') || form.phone !== (person.phone || '');
    const field = 'p-2.5 bg-slate-50 rounded-xl border border-slate-200 text-sm outline-none focus:border-indigo-500';

    return (
        <div className="space-y-6">
            <Link to="/people" className="inline-flex items-center gap-1 text-sm text-slate-500 hover:text-indigo-600">
                <ArrowLeft size={16} /> All people
            </Link>

            <div className="bg-white rounded-3xl border border-slate-200 p-6 flex flex-col md:flex-row gap-6 items-start">
                {person.cover_face_id ? (
                    <img src={faceThumbUrl(person.cover_face_id)} alt={person.name} className="w-32 h-32 rounded-3xl object-cover bg-slate-100" />
                ) : (
                    <div className="w-32 h-32 rounded-3xl bg-slate-100 flex items-center justify-center text-slate-300">
                        <UserRound size={56} />
                    </div>
                )}
                <div className="flex-1 w-full space-y-3">
                    <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="text-2xl font-black text-slate-900 w-full outline-none border-b border-transparent focus:border-indigo-400" />
                    <p className="text-sm text-slate-400">
                        {person.photo_count} photo{person.photo_count !== 1 ? 's' : ''} · {person.face_count} face{person.face_count !== 1 ? 's' : ''}
                    </p>
                    <div className="grid sm:grid-cols-2 gap-2">
                        <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} placeholder="Email (for sharing)" className={field} />
                        <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} placeholder="WhatsApp number e.g. 919876543210" className={field} />
                    </div>
                    <div className="flex flex-wrap gap-2 pt-1">
                        <button onClick={save} disabled={!dirty || saving} className="bg-slate-900 disabled:opacity-40 text-white px-4 py-2 rounded-xl text-sm font-bold flex items-center gap-2">
                            {saving ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />} Save
                        </button>
                        <button onClick={() => setSharing(true)} disabled={!photos.length} className="bg-indigo-600 disabled:opacity-40 text-white px-4 py-2 rounded-xl text-sm font-bold flex items-center gap-2">
                            <Share2 size={14} /> Send {Math.min(photos.length, 25)} photos
                        </button>
                        <button onClick={remove} className="border border-red-200 text-red-600 px-4 py-2 rounded-xl text-sm font-bold flex items-center gap-2">
                            <Trash2 size={14} /> Forget
                        </button>
                    </div>
                </div>
            </div>

            <PhotoGrid photos={photos} onOpen={setOpenPhoto} />

            {openPhoto && <PhotoModal photo={openPhoto} onClose={() => setOpenPhoto(null)} onChanged={load} />}
            {sharing && (
                <ShareDialog
                    photoIds={photos.slice(0, 25).map((p) => p.id)}
                    initialMethod={person.email ? 'email' : person.phone ? 'whatsapp' : 'email'}
                    initialRecipient={person.email || person.phone || ''}
                    onClose={() => setSharing(false)}
                />
            )}
        </div>
    );
};

export default PersonDetail;
