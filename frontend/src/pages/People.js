import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Users, Tag, Loader2, UserRound } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { errorMessage, faceThumbUrl } from '../utils/api';
import { useApp } from '../Context/AppContext';

const UnknownFace = ({ face, names, onLabeled }) => {
    const [name, setName] = useState('');
    const [busy, setBusy] = useState(false);

    const save = async () => {
        if (!name.trim()) return;
        setBusy(true);
        try {
            const { data } = await api.post(`/faces/${face.id}/label`, { name: name.trim() });
            toast.success(data.message);
            onLabeled();
        } catch (err) {
            toast.error(errorMessage(err, 'Labeling failed'));
            setBusy(false);
        }
    };

    return (
        <div className="bg-white rounded-2xl border border-slate-200 p-2 space-y-2">
            <img src={faceThumbUrl(face.id)} alt="Unknown face" className="w-full aspect-square object-cover rounded-xl bg-slate-100" loading="lazy" />
            <div className="flex gap-1">
                <input
                    list="known-names"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && save()}
                    placeholder="Name"
                    className="flex-1 min-w-0 text-xs p-2 border border-slate-200 rounded-lg outline-none focus:border-indigo-500"
                />
                <button onClick={save} disabled={busy || !name.trim()} className="bg-slate-900 text-white px-2 rounded-lg disabled:opacity-40" aria-label="Save name">
                    {busy ? <Loader2 size={12} className="animate-spin" /> : <Tag size={12} />}
                </button>
            </div>
            <datalist id="known-names">
                {names.map((n) => (
                    <option key={n} value={n} />
                ))}
            </datalist>
        </div>
    );
};

const People = () => {
    const { dataVersion, refreshData } = useApp();
    const [people, setPeople] = useState([]);
    const [unknown, setUnknown] = useState([]);
    const [loading, setLoading] = useState(true);

    const load = useCallback(async () => {
        try {
            const [p, u] = await Promise.all([api.get('/people'), api.get('/faces/unlabeled', { params: { limit: 48 } })]);
            setPeople(p.data);
            setUnknown(u.data);
        } catch (err) {
            toast.error(errorMessage(err, 'Could not load people'));
        } finally {
            setLoading(false);
        }
    }, []);

    useEffect(() => {
        load();
    }, [load, dataVersion]);

    if (loading) {
        return (
            <div className="flex justify-center py-20">
                <Loader2 className="animate-spin text-indigo-600" size={32} />
            </div>
        );
    }

    return (
        <div className="space-y-10">
            <section>
                <h2 className="text-3xl font-extrabold text-slate-900 tracking-tight mb-1">People</h2>
                <p className="text-slate-500 text-sm mb-6">Each person is a smart folder: new photos of them are added automatically.</p>
                {people.length ? (
                    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-6 gap-4">
                        {people.map((p) => (
                            <Link key={p.id} to={`/people/${p.id}`} className="bg-white rounded-3xl border border-slate-200 p-3 hover:shadow-lg hover:-translate-y-1 transition-all text-center">
                                {p.cover_face_id ? (
                                    <img src={faceThumbUrl(p.cover_face_id)} alt={p.name} className="w-full aspect-square object-cover rounded-2xl bg-slate-100" loading="lazy" />
                                ) : (
                                    <div className="w-full aspect-square rounded-2xl bg-slate-100 flex items-center justify-center text-slate-300">
                                        <UserRound size={48} />
                                    </div>
                                )}
                                <p className="font-bold text-slate-800 mt-3 truncate">{p.name}</p>
                                <p className="text-xs text-slate-400">
                                    {p.photo_count} photo{p.photo_count !== 1 ? 's' : ''}
                                </p>
                            </Link>
                        ))}
                    </div>
                ) : (
                    <div className="bg-white p-12 rounded-3xl border-2 border-dashed border-slate-200 text-center">
                        <Users className="mx-auto text-slate-300 mb-3" size={40} />
                        <p className="text-slate-500 font-semibold">No one is named yet</p>
                        <p className="text-slate-400 text-sm">Name the faces below (or in any photo) and Drishyamitra will recognise them from then on.</p>
                    </div>
                )}
            </section>

            {unknown.length > 0 && (
                <section>
                    <h3 className="text-xl font-bold text-slate-800 mb-1">Who are these people?</h3>
                    <p className="text-slate-500 text-sm mb-4">Naming one face also names every similar face in your library.</p>
                    <div className="grid grid-cols-2 sm:grid-cols-4 md:grid-cols-6 lg:grid-cols-8 gap-3">
                        {unknown.map((f) => (
                            <UnknownFace
                                key={f.id}
                                face={f}
                                names={people.map((p) => p.name)}
                                onLabeled={() => {
                                    load();
                                    refreshData();
                                }}
                            />
                        ))}
                    </div>
                </section>
            )}
        </div>
    );
};

export default People;
