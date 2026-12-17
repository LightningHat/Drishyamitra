import React from 'react';
import { motion } from 'framer-motion';
import { CheckCircle2, Circle, Loader2, AlertTriangle, Users } from 'lucide-react';
import { photoUrl } from '../utils/api';

const StatusBadge = ({ photo }) => {
    if (photo.status === 'pending' || photo.status === 'processing') {
        return (
            <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full font-bold uppercase bg-amber-100 text-amber-700">
                <Loader2 size={10} className="animate-spin" /> Processing
            </span>
        );
    }
    if (photo.status === 'failed') {
        return (
            <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full font-bold uppercase bg-red-100 text-red-700" title={photo.error || ''}>
                <AlertTriangle size={10} /> Failed
            </span>
        );
    }
    if (photo.face_count === 0) {
        return <span className="text-[10px] px-2 py-0.5 rounded-full font-bold uppercase bg-slate-100 text-slate-500">No faces</span>;
    }
    return (
        <span className="inline-flex items-center gap-1 text-[10px] px-2 py-0.5 rounded-full font-bold uppercase bg-green-100 text-green-700">
            <Users size={10} /> {photo.face_count}
        </span>
    );
};

const PhotoGrid = ({ photos, onOpen, selectable = false, selected = new Set(), onToggle, compact = false }) => {
    if (!photos.length) return null;
    const cols = compact ? 'grid-cols-3 gap-2' : 'grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4';
    return (
        <div className={`grid ${cols}`}>
            {photos.map((photo) => {
                const isSelected = selected.has(photo.id);
                return (
                    <motion.div
                        key={photo.id}
                        layout
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className={`bg-white rounded-2xl border overflow-hidden shadow-sm cursor-pointer group ${isSelected ? 'border-indigo-500 ring-2 ring-indigo-400' : 'border-slate-200'}`}
                        onClick={() => (selectable ? onToggle?.(photo.id) : onOpen?.(photo))}
                    >
                        <div className="aspect-square bg-slate-100 relative overflow-hidden">
                            <img
                                src={photoUrl(photo.id)}
                                loading="lazy"
                                className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-300"
                                alt={photo.original_name}
                            />
                            {selectable && (
                                <div className="absolute top-2 left-2 text-white drop-shadow">
                                    {isSelected ? <CheckCircle2 className="fill-indigo-600" /> : <Circle />}
                                </div>
                            )}
                        </div>
                        {!compact && (
                            <div className="p-3 space-y-1">
                                <div className="flex justify-between items-center gap-2">
                                    <h4 className="text-xs font-semibold text-slate-700 truncate" title={photo.original_name}>
                                        {photo.original_name}
                                    </h4>
                                    <StatusBadge photo={photo} />
                                </div>
                                <p className="text-[11px] text-slate-400 truncate">
                                    {photo.people?.length ? photo.people.join(', ') : '\u00a0'}
                                </p>
                            </div>
                        )}
                    </motion.div>
                );
            })}
        </div>
    );
};

export default PhotoGrid;
