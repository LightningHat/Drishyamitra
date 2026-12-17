import { createPortal } from 'react-dom';
import React, { useCallback, useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { X, Tag, Trash2, Share2, Download, RefreshCw, UserX, Loader2, AlertTriangle, Check } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { errorMessage, faceThumbUrl, photoUrl } from '../utils/api';
import ShareDialog from './ShareDialog';

const FaceRow = ({ face, index, people, highlighted, onHover, onChanged }) => {
    const [name, setName] = useState(face.person_name || '');
    const [busy, setBusy] = useState(false);

    useEffect(() => {
        setName(face.person_name || '');
    }, [face.person_name]);

    const label = async () => {
        if (!name.trim() || name.trim() === face.person_name) return;
        setBusy(true);
        try {
            const { data } = await api.post(`/faces/${face.id}/label`, { name: name.trim() });
            toast.success(data.message);
            onChanged();
        } catch (err) {
            toast.error(errorMessage(err, 'Labeling failed'));
        } finally {
            setBusy(false);
        }
    };

    const unlabel = async () => {
        await api.delete(`/faces/${face.id}/label`).catch((err) => toast.error(errorMessage(err)));
        onChanged();
    };

    const remove = async () => {
        if (!window.confirm('Remove this detection? Use this for false positives.')) return;
        await api.delete(`/faces/${face.id}`).catch((err) => toast.error(errorMessage(err)));
        onChanged();
    };

    return (
        <div
            onMouseEnter={() => onHover(face.id)}
            onMouseLeave={() => onHover(null)}
            className={`p-3 rounded-xl border space-y-2 ${highlighted ? 'border-indigo-400 bg-indigo-50' : 'border-slate-100 bg-slate-50'}`}
        >
            <div className="flex items-center gap-3">
                <img src={faceThumbUrl(face.id)} alt="" className="w-12 h-12 rounded-lg object-cover bg-slate-200" />
                <div className="flex-1 min-w-0">
                    <p className="text-sm font-semibold text-slate-800 truncate">
                        {index + 1}. {face.person_name || 'Unknown'}
                        {face.match_score != null && (
                            <span className="ml-1 text-[10px] text-slate-400 font-normal">auto {Math.round(face.match_score * 100)}%</span>
                        )}
                    </p>
                    <p className="text-[11px] text-slate-400">
                        {[face.age && `~${face.age} yrs`, face.gender, face.emotion].filter(Boolean).join(' · ')}
                    </p>
                </div>
                {face.person_id && (
                    <button onClick={unlabel} title="Remove name" className="p-1.5 text-slate-400 hover:text-amber-600">
                        <UserX size={16} />
                    </button>
                )}
                <button onClick={remove} title="Not a face / remove detection" className="p-1.5 text-slate-400 hover:text-red-600">
                    <Trash2 size={16} />
                </button>
            </div>
            <div className="flex gap-2">
                <input
                    list="people-names"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && label()}
                    placeholder="Who is this?"
                    className="flex-1 min-w-0 p-2 bg-white rounded-lg border border-slate-200 text-sm outline-none focus:border-indigo-500"
                />
                <button
                    onClick={label}
                    disabled={busy || !name.trim() || name.trim() === face.person_name}
                    className="bg-slate-900 disabled:opacity-40 text-white px-3 rounded-lg text-sm font-bold flex items-center gap-1"
                >
                    {busy ? <Loader2 size={14} className="animate-spin" /> : <Tag size={14} />}
                </button>
            </div>
            <datalist id="people-names">
                {people.map((p) => (
                    <option key={p.id} value={p.name} />
                ))}
            </datalist>
        </div>
    );
};

const PhotoModal = ({ photo: initial, onClose, onChanged }) => {
    const [photo, setPhoto] = useState(initial);
    const [people, setPeople] = useState([]);
    const [hovered, setHovered] = useState(null);
    const [sharing, setSharing] = useState(false);
    const [tags, setTags] = useState(initial.tags || '');

    const load = useCallback(async () => {
        try {
            const [{ data: p }, { data: ppl }] = await Promise.all([api.get(`/photos/${initial.id}`), api.get('/people')]);
            setPhoto(p);
            setTags(p.tags || '');
            setPeople(ppl);
        } catch (err) {
            toast.error(errorMessage(err, 'Could not load photo'));
        }
    }, [initial.id]);

    useEffect(() => {
        load();
    }, [load]);

    // Keep refreshing while the AI is still working on this photo.
    useEffect(() => {
        if (photo.status !== 'pending' && photo.status !== 'processing') return undefined;
        const t = setInterval(load, 3000);
        return () => clearInterval(t);
    }, [photo.status, load]);

    useEffect(() => {
        const onKey = (e) => e.key === 'Escape' && !sharing && onClose();
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, [onClose, sharing]);

    const changed = () => {
        load();
        onChanged?.();
    };

    const saveTags = async () => {
        if ((photo.tags || '') === tags) return;
        try {
            await api.patch(`/photos/${photo.id}`, { tags });
            toast.success('Tags saved');
            changed();
        } catch (err) {
            toast.error(errorMessage(err));
        }
    };

    const reprocess = async () => {
        try {
            await api.post(`/photos/${photo.id}/reprocess`);
            toast.success('Re-running face recognition...');
        } catch (err) {
            toast.error(errorMessage(err, 'Could not re-run face recognition'));
        }
        changed();
    };

    const remove = async () => {
        if (!window.confirm('Delete this photo permanently?')) return;
        try {
            await api.delete(`/photos/${photo.id}`);
            toast.success('Photo deleted');
            onChanged?.();
            onClose();
        } catch (err) {
            toast.error(errorMessage(err));
        }
    };

    const w = photo.width || 1;
    const h = photo.height || 1;
    const processing = photo.status === 'pending' || photo.status === 'processing';

    return createPortal(
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-2 sm:p-4" onClick={onClose}>
            <motion.div
                initial={{ scale: 0.95, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                onClick={(e) => e.stopPropagation()}
                className="bg-white rounded-3xl overflow-hidden max-w-6xl w-full max-h-[95vh] flex flex-col md:flex-row"
            >
                <div className="bg-slate-900 flex-1 flex items-center justify-center p-4 min-h-[40vh]">
                    {/* inline-block wrapper is exactly the rendered image size, so % boxes line up */}
                    <div className="relative inline-block">
                        <img src={photoUrl(photo.id)} alt={photo.original_name} className="block max-h-[60vh] md:max-h-[85vh] max-w-full object-contain" />
                        {photo.faces?.map((face, i) =>
                            face.box ? (
                                <div
                                    key={face.id}
                                    onMouseEnter={() => setHovered(face.id)}
                                    onMouseLeave={() => setHovered(null)}
                                    className={`absolute border-2 rounded-md transition-colors ${hovered === face.id ? 'border-yellow-300' : face.person_id ? 'border-green-400' : 'border-indigo-400'}`}
                                    style={{
                                        left: `${(face.box.x / w) * 100}%`,
                                        top: `${(face.box.y / h) * 100}%`,
                                        width: `${(face.box.w / w) * 100}%`,
                                        height: `${(face.box.h / h) * 100}%`,
                                    }}
                                >
                                    <span className="absolute -top-6 left-0 bg-black/70 text-white text-[10px] px-1.5 py-0.5 rounded whitespace-nowrap">
                                        {i + 1}. {face.person_name || 'Unknown'}
                                    </span>
                                </div>
                            ) : null
                        )}
                    </div>
                </div>

                <div className="w-full md:w-96 p-5 flex flex-col bg-white overflow-y-auto">
                    <div className="flex justify-between items-start mb-4">
                        <div className="min-w-0">
                            <h3 className="font-bold text-lg text-slate-800 truncate" title={photo.original_name}>{photo.original_name}</h3>
                            <p className="text-xs text-slate-400">
                                {photo.taken_at ? `Taken ${new Date(photo.taken_at).toLocaleString()}` : `Uploaded ${new Date(photo.upload_date).toLocaleString()}`}
                            </p>
                        </div>
                        <button onClick={onClose} className="p-2 hover:bg-slate-100 rounded-full" aria-label="Close">
                            <X size={20} />
                        </button>
                    </div>

                    <div className="flex flex-wrap gap-2 mb-5">
                        <button onClick={() => setSharing(true)} className="flex-1 bg-indigo-600 text-white px-3 py-2 rounded-xl text-sm font-bold flex items-center justify-center gap-1.5">
                            <Share2 size={15} /> Share
                        </button>
                        <a href={photoUrl(photo.id, { download: true })} className="px-3 py-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50" title="Download">
                            <Download size={16} />
                        </a>
                        <button onClick={reprocess} disabled={processing} className="px-3 py-2 rounded-xl border border-slate-200 text-slate-600 hover:bg-slate-50 disabled:opacity-40" title="Re-run face recognition">
                            <RefreshCw size={16} />
                        </button>
                        <button onClick={remove} className="px-3 py-2 rounded-xl border border-slate-200 text-red-500 hover:bg-red-50" title="Delete photo">
                            <Trash2 size={16} />
                        </button>
                    </div>

                    <div className="mb-5">
                        <p className="text-xs font-bold text-slate-400 uppercase mb-1">Event / tags</p>
                        <div className="flex gap-2">
                            <input
                                value={tags}
                                onChange={(e) => setTags(e.target.value)}
                                onKeyDown={(e) => e.key === 'Enter' && saveTags()}
                                placeholder="e.g. Diwali 2022, Goa trip"
                                className="flex-1 p-2 bg-slate-50 rounded-lg border border-slate-200 text-sm outline-none focus:border-indigo-500"
                            />
                            <button onClick={saveTags} disabled={(photo.tags || '') === tags} className="px-3 rounded-lg bg-slate-900 text-white disabled:opacity-30">
                                <Check size={14} />
                            </button>
                        </div>
                    </div>

                    <p className="text-xs font-bold text-slate-400 uppercase mb-2">
                        People in this photo {photo.faces ? `(${photo.faces.length})` : ''}
                    </p>
                    {processing && (
                        <div className="flex items-center gap-2 text-sm text-amber-700 bg-amber-50 rounded-xl p-3">
                            <Loader2 size={16} className="animate-spin" /> AI is detecting faces...
                        </div>
                    )}
                    {photo.status === 'failed' && (
                        <div className="flex items-start gap-2 text-sm text-red-700 bg-red-50 rounded-xl p-3">
                            <AlertTriangle size={16} className="shrink-0 mt-0.5" /> <span>Processing failed: {photo.error || 'unknown error'}. Try re-running.</span>
                        </div>
                    )}
                    {photo.status === 'done' && !photo.faces?.length && <p className="text-sm text-slate-400">No faces detected.</p>}
                    <div className="space-y-2">
                        {photo.faces?.map((face, i) => (
                            <FaceRow key={face.id} face={face} index={i} people={people} highlighted={hovered === face.id} onHover={setHovered} onChanged={changed} />
                        ))}
                    </div>
                </div>
            </motion.div>
            {sharing && (
                <div onClick={(e) => e.stopPropagation()}>
                    <ShareDialog photoIds={[photo.id]} onClose={() => setSharing(false)} />
                </div>
            )}
        </div>,
        document.body
    );
};

export default PhotoModal;
