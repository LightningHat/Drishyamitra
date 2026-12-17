import React, { useEffect, useState } from 'react';
import { Mail, MessageCircle, CheckCircle2, XCircle, Loader2, History as HistoryIcon } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { errorMessage, photoUrl } from '../utils/api';

const History = () => {
    const [entries, setEntries] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        api.get('/delivery/history')
            .then(({ data }) => setEntries(data))
            .catch((err) => toast.error(errorMessage(err, 'Could not load history')))
            .finally(() => setLoading(false));
    }, []);

    if (loading) {
        return (
            <div className="flex justify-center py-20">
                <Loader2 className="animate-spin text-indigo-600" size={32} />
            </div>
        );
    }

    const sent = entries.filter((e) => e.status === 'Success').length;

    return (
        <div className="space-y-6">
            <div>
                <h2 className="text-3xl font-extrabold text-slate-900 tracking-tight">Delivery History</h2>
                <p className="text-slate-500 text-sm mt-1">
                    {entries.length ? `${sent} delivered · ${entries.length - sent} failed` : 'Photos you send by email or WhatsApp appear here.'}
                </p>
            </div>

            {entries.length ? (
                <div className="bg-white rounded-3xl border border-slate-200 overflow-x-auto">
                    <table className="w-full text-sm">
                        <thead className="text-left text-xs uppercase text-slate-400 border-b">
                            <tr>
                                <th className="p-4">Photo</th>
                                <th className="p-4">Method</th>
                                <th className="p-4">Recipient</th>
                                <th className="p-4">Status</th>
                                <th className="p-4">When</th>
                            </tr>
                        </thead>
                        <tbody>
                            {entries.map((e) => (
                                <tr key={e.id} className="border-b last:border-0">
                                    <td className="p-4">
                                        <div className="flex items-center gap-3">
                                            {e.photo_id ? (
                                                <img src={photoUrl(e.photo_id)} alt="" className="w-10 h-10 rounded-lg object-cover bg-slate-100" loading="lazy" />
                                            ) : (
                                                <div className="w-10 h-10 rounded-lg bg-slate-100" title="Photo deleted" />
                                            )}
                                            <span className="truncate max-w-[12rem] text-slate-700">{e.photo_name || 'Deleted photo'}</span>
                                        </div>
                                    </td>
                                    <td className="p-4">
                                        <span className="inline-flex items-center gap-1.5 text-slate-600">
                                            {e.method === 'Email' ? <Mail size={14} /> : <MessageCircle size={14} />} {e.method}
                                        </span>
                                    </td>
                                    <td className="p-4 text-slate-600">{e.recipient}</td>
                                    <td className="p-4">
                                        {e.status === 'Success' ? (
                                            <span className="inline-flex items-center gap-1 text-green-600 font-semibold">
                                                <CheckCircle2 size={14} /> Sent
                                            </span>
                                        ) : (
                                            <span className="inline-flex items-center gap-1 text-red-600 font-semibold" title={e.detail || ''}>
                                                <XCircle size={14} /> Failed
                                            </span>
                                        )}
                                        {e.status !== 'Success' && e.detail && <p className="text-[11px] text-slate-400 max-w-[16rem]">{e.detail}</p>}
                                    </td>
                                    <td className="p-4 text-slate-400 whitespace-nowrap">{new Date(e.timestamp).toLocaleString()}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            ) : (
                <div className="bg-white p-16 rounded-3xl border-2 border-dashed border-slate-200 text-center">
                    <HistoryIcon className="mx-auto text-slate-300 mb-3" size={40} />
                    <p className="text-slate-400">No deliveries yet.</p>
                </div>
            )}
        </div>
    );
};

export default History;
