import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Upload, RefreshCcw, Share2, X, CheckSquare, Search, Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { errorMessage } from '../utils/api';
import { useApp } from '../Context/AppContext';
import PhotoGrid from '../components/PhotoGrid';
import PhotoModal from '../components/PhotoModal';
import ShareDialog from '../components/ShareDialog';

const Stat = ({ label, value, tone = 'text-slate-800' }) => (
    <div className="bg-white rounded-2xl border border-slate-200 px-4 py-3">
        <p className="text-[11px] font-bold text-slate-400 uppercase">{label}</p>
        <p className={`text-2xl font-black ${tone}`}>{value ?? '–'}</p>
    </div>
);

const Gallery = () => {
    const { dataVersion, refreshData } = useApp();
    const [photos, setPhotos] = useState([]);
    const [stats, setStats] = useState(null);
    const [people, setPeople] = useState([]);
    const [loading, setLoading] = useState(true);
    const [selectedPhoto, setSelectedPhoto] = useState(null);
    const [filters, setFilters] = useState({ person: '', year: '', q: '', unlabeled: false });
    const [uploading, setUploading] = useState(false);
    const [dragging, setDragging] = useState(false);
    const [selectMode, setSelectMode] = useState(false);
    const [selected, setSelected] = useState(new Set());
    const [sharing, setSharing] = useState(false);
    const fileInput = useRef(null);

    const fetchAll = useCallback(async () => {
        const params = {};
        if (filters.person) params.person = filters.person;
        if (filters.year) params.year = filters.year;
        if (filters.q) params.q = filters.q;
        if (filters.unlabeled) params.unlabeled = 1;
        try {
            const [p, s, ppl] = await Promise.all([api.get('/photos', { params }), api.get('/photos/stats'), api.get('/people')]);
            setPhotos(p.data);
            setStats(s.data);
            setPeople(ppl.data);
        } catch (err) {
            if (err?.response?.status !== 401) toast.error(errorMessage(err, 'Could not load gallery'), { id: 'gallery-error' });
        } finally {
            setLoading(false);
        }
    }, [filters]);

    useEffect(() => {
        fetchAll();
    }, [fetchAll, dataVersion]);

    // Poll quickly while the AI is processing, slowly otherwise.
    const busy = stats?.processing > 0;
    useEffect(() => {
        const t = setInterval(fetchAll, busy ? 3000 : 30000);
        return () => clearInterval(t);
    }, [fetchAll, busy]);

    const uploadFiles = async (fileList) => {
        const files = Array.from(fileList || []).filter((f) => f.type.startsWith('image/'));
        if (!files.length) return toast.error('Please choose image files');
        setUploading(true);
        const toastId = toast.loading(`Uploading 0/${files.length}...`);
        let ok = 0;
        // Upload one at a time so large batches stay under the per-request size limit.
        for (const [i, file] of files.entries()) {
            const formData = new FormData();
            formData.append('files', file);
            try {
                await api.post('/photos/upload', formData, {
                    onUploadProgress: (p) => {
                        const pct = p.total ? Math.round((p.loaded * 100) / p.total) : 0;
                        toast.loading(`Uploading ${i + 1}/${files.length} (${pct}%)`, { id: toastId });
                    },
                });
                ok += 1;
            } catch (err) {
                toast.error(`${file.name}: ${errorMessage(err, 'upload failed')}`);
            }
        }
        setUploading(false);
        if (ok) toast.success(`Uploaded ${ok} photo${ok > 1 ? 's' : ''}. AI is finding faces...`, { id: toastId });
        else toast.dismiss(toastId);
        if (fileInput.current) fileInput.current.value = '';
        fetchAll();
    };

    const toggle = (id) =>
        setSelected((prev) => {
            const next = new Set(prev);
            next.has(id) ? next.delete(id) : next.add(id);
            return next;
        });

    const exitSelect = () => {
        setSelectMode(false);
        setSelected(new Set());
    };

    const deleteSelected = async () => {
        if (!window.confirm(`Delete ${selected.size} photo(s) permanently?`)) return;
        const results = await Promise.all([...selected].map((id) => api.delete(`/photos/${id}`).then(() => true, () => false)));
        const failed = results.filter((ok) => !ok).length;
        if (failed) toast.error(`${failed} photo(s) could not be deleted`);
        if (failed < results.length) toast.success(`Deleted ${results.length - failed} photo(s)`);
        exitSelect();
        refreshData();
    };

    const hasFilters = filters.person || filters.year || filters.q || filters.unlabeled;

    return (
        <div
            className="space-y-6"
            onDragOver={(e) => {
                e.preventDefault();
                setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
                e.preventDefault();
                setDragging(false);
                uploadFiles(e.dataTransfer.files);
            }}
        >
            <div className="flex flex-wrap justify-between items-center gap-4">
                <div>
                    <h2 className="text-3xl font-extrabold text-slate-900 tracking-tight">Your Memories</h2>
                    <div className="flex items-center text-slate-500 text-sm mt-1">
                        <RefreshCcw size={14} className={`mr-2 ${busy ? 'animate-spin' : ''}`} />
                        {busy ? `AI is processing ${stats.processing} photo(s)...` : 'All photos processed'}
                    </div>
                </div>
                <div className="flex gap-2">
                    {selectMode ? (
                        <>
                            <button
                                disabled={!selected.size}
                                onClick={() => setSharing(true)}
                                className="bg-indigo-600 disabled:opacity-40 text-white px-4 py-3 rounded-2xl text-sm font-bold flex items-center gap-2"
                            >
                                <Share2 size={16} /> Share {selected.size || ''}
                            </button>
                            <button disabled={!selected.size} onClick={deleteSelected} className="border border-red-200 text-red-600 disabled:opacity-40 px-4 py-3 rounded-2xl text-sm font-bold">
                                Delete
                            </button>
                            <button onClick={exitSelect} className="border border-slate-200 px-3 rounded-2xl text-slate-500" aria-label="Cancel selection">
                                <X size={18} />
                            </button>
                        </>
                    ) : (
                        <>
                            <button onClick={() => setSelectMode(true)} disabled={!photos.length} className="border border-slate-200 bg-white px-4 py-3 rounded-2xl text-sm font-bold text-slate-600 flex items-center gap-2 disabled:opacity-40">
                                <CheckSquare size={16} /> Select
                            </button>
                            <label className={`bg-indigo-600 text-white px-6 py-3 rounded-2xl text-sm font-bold shadow-xl cursor-pointer hover:bg-indigo-700 transition-all flex items-center gap-2 ${uploading ? 'opacity-60 pointer-events-none' : ''}`}>
                                {uploading ? <Loader2 size={18} className="animate-spin" /> : <Upload size={18} />}
                                <span>Upload Photos</span>
                                <input ref={fileInput} type="file" accept="image/*" multiple hidden onChange={(e) => uploadFiles(e.target.files)} />
                            </label>
                        </>
                    )}
                </div>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <Stat label="Photos" value={stats?.photos} />
                <Stat label="People" value={stats?.people} tone="text-indigo-600" />
                <Stat label="Faces found" value={stats?.faces} />
                <Stat label="Unnamed faces" value={stats?.unlabeled_faces} tone={stats?.unlabeled_faces ? 'text-amber-600' : 'text-slate-800'} />
            </div>

            <div className="flex flex-wrap gap-2 items-center bg-white border border-slate-200 rounded-2xl p-3">
                <div className="flex items-center gap-2 w-full sm:w-auto sm:flex-1 sm:min-w-[12rem] px-2 py-1">
                    <Search size={16} className="text-slate-400" />
                    <input
                        value={filters.q}
                        onChange={(e) => setFilters({ ...filters, q: e.target.value })}
                        placeholder="Search by event, tag or file name"
                        className="flex-1 text-sm outline-none"
                    />
                </div>
                <select value={filters.person} onChange={(e) => setFilters({ ...filters, person: e.target.value })} className="text-sm border border-slate-200 rounded-xl px-3 py-2 bg-white">
                    <option value="">Everyone</option>
                    {people.map((p) => (
                        <option key={p.id} value={p.id}>
                            {p.name} ({p.photo_count})
                        </option>
                    ))}
                </select>
                <input
                    type="number"
                    value={filters.year}
                    onChange={(e) => setFilters({ ...filters, year: e.target.value })}
                    placeholder="Year"
                    min="1950"
                    max="2100"
                    className="w-24 text-sm border border-slate-200 rounded-xl px-3 py-2"
                />
                <label className="flex items-center gap-2 text-sm text-slate-600 px-2">
                    <input type="checkbox" checked={filters.unlabeled} onChange={(e) => setFilters({ ...filters, unlabeled: e.target.checked })} />
                    Unnamed faces
                </label>
                {hasFilters && (
                    <button onClick={() => setFilters({ person: '', year: '', q: '', unlabeled: false })} className="text-sm text-indigo-600 font-semibold px-2">
                        Clear
                    </button>
                )}
            </div>

            {dragging && (
                <div className="border-2 border-dashed border-indigo-400 bg-indigo-50 rounded-3xl p-10 text-center text-indigo-600 font-bold">Drop photos to upload</div>
            )}

            {loading ? (
                <div className="flex justify-center py-20">
                    <Loader2 className="animate-spin text-indigo-600" size={32} />
                </div>
            ) : photos.length ? (
                <PhotoGrid photos={photos} onOpen={setSelectedPhoto} selectable={selectMode} selected={selected} onToggle={toggle} />
            ) : (
                <div className="bg-white p-16 rounded-3xl border-2 border-dashed border-slate-200 text-center">
                    <h3 className="text-xl font-bold text-slate-500 mb-2">{hasFilters ? 'No photos match these filters' : 'No photos yet'}</h3>
                    <p className="text-slate-400 text-sm">
                        {hasFilters ? 'Try clearing the filters.' : 'Upload or drag & drop photos. Drishyamitra will find the faces and group them by person.'}
                    </p>
                </div>
            )}

            {selectedPhoto && <PhotoModal photo={selectedPhoto} onClose={() => setSelectedPhoto(null)} onChanged={fetchAll} />}
            {sharing && <ShareDialog photoIds={[...selected]} onClose={() => setSharing(false)} onSent={exitSelect} />}
        </div>
    );
};

export default Gallery;
