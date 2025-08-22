import { useMemo, useState } from "react";
import { Plus, Search, Trash2, Pencil, Phone, Building2, User2, Tags } from "lucide-react";
import { create } from "zustand";
import "./App.css";
import "./index.css";

export type Category = "MÜDÜRLÜK" | "BİRİM" | "KİŞİ" | "ÜNVAN" | "TELEFON";

export interface GuideEntry {
	id: string;
	kategori: Category;
	mudurluk?: string;
	birim?: string;
	kisi?: string;
	unvan?: string;
	telefon?: string;
	not?: string;
	createdAt: number;
	updatedAt: number;
}

interface GuideState {
	entries: GuideEntry[];
	addEntry: (entry: Omit<GuideEntry, "id" | "createdAt" | "updatedAt">) => void;
	updateEntry: (id: string, patch: Partial<GuideEntry>) => void;
	removeEntry: (id: string) => void;
	load: () => void;
}

const STORAGE_KEY = "rehber.entries.v1";

const useGuideStore = create<GuideState>((set, get) => ({
	entries: [],
	addEntry: (entry) => {
		const now = Date.now();
		const newEntry: GuideEntry = { id: crypto.randomUUID(), createdAt: now, updatedAt: now, ...entry };
		const next = [newEntry, ...get().entries];
		localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
		set({ entries: next });
	},
	updateEntry: (id, patch) => {
		const now = Date.now();
		const next = get().entries.map((e) => (e.id === id ? { ...e, ...patch, updatedAt: now } : e));
		localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
		set({ entries: next });
	},
	removeEntry: (id) => {
		const next = get().entries.filter((e) => e.id !== id);
		localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
		set({ entries: next });
	},
	load: () => {
		const raw = localStorage.getItem(STORAGE_KEY);
		if (raw) {
			try {
				const parsed = JSON.parse(raw) as GuideEntry[];
				set({ entries: parsed });
			} catch {}
		}
	},
}));

const kategoriOptions: { value: Category; label: string }[] = [
	{ value: "MÜDÜRLÜK", label: "Müdürlük" },
	{ value: "BİRİM", label: "Birim" },
	{ value: "KİŞİ", label: "Kişi" },
	{ value: "ÜNVAN", label: "Ünvan" },
	{ value: "TELEFON", label: "Telefon" },
];

function useLoadOnMount() {
	const load = useGuideStore((s) => s.load);
	useState(() => {
		load();
		return undefined;
	});
}

// Toolbar removed (unused)
function EntryCard({ entry, onEdit, onDelete }: { entry: GuideEntry; onEdit: () => void; onDelete: () => void }) {
	return (
		<div className="card bg-base-100 shadow-md hover:shadow-lg transition">
			<div className="card-body">
				<div className="flex items-center justify-between">
					<div className="flex items-center gap-2">
						<span className="badge badge-outline">
							<Tags className="mr-1" size={14} /> {entry.kategori}
						</span>
						{entry.kisi && (
							<span className="flex items-center gap-1"><User2 size={16} /> {entry.kisi}</span>
						)}
					</div>
					<div className="flex items-center gap-2">
						<button className="btn btn-sm btn-ghost" onClick={onEdit}>
							<Pencil size={16} />
						</button>
						<button className="btn btn-sm btn-error" onClick={onDelete}>
							<Trash2 size={16} />
						</button>
					</div>
				</div>
				<div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-sm">
					{entry.mudurluk && (
						<div className="flex items-center gap-2"><Building2 size={16} /> <span className="font-medium">Müdürlük:</span> {entry.mudurluk}</div>
					)}
					{entry.birim && (
						<div className="flex items-center gap-2"><Building2 size={16} /> <span className="font-medium">Birim:</span> {entry.birim}</div>
					)}
					{entry.unvan && (
						<div className="flex items-center gap-2"><Tags size={16} /> <span className="font-medium">Ünvan:</span> {entry.unvan}</div>
					)}
					{entry.telefon && (
						<div className="flex items-center gap-2"><Phone size={16} /> <span className="font-medium">Telefon:</span> {entry.telefon}</div>
					)}
					{entry.not && (
						<div className="opacity-80"><span className="font-medium">Not:</span> {entry.not}</div>
					)}
				</div>
			</div>
		</div>
	);
}

function EntryForm({ initial, onSubmit, onCancel }: { initial?: Partial<GuideEntry>; onSubmit: (values: Omit<GuideEntry, "id" | "createdAt" | "updatedAt">) => void; onCancel: () => void }) {
	const [values, setValues] = useState<Omit<GuideEntry, "id" | "createdAt" | "updatedAt">>({
		kategori: (initial?.kategori as Category) || "KİŞİ",
		mudurluk: initial?.mudurluk || "",
		birim: initial?.birim || "",
		kisi: initial?.kisi || "",
		unvan: initial?.unvan || "",
		telefon: initial?.telefon || "",
		not: initial?.not || "",
	});

	return (
		<form
			className="grid grid-cols-1 sm:grid-cols-2 gap-3"
			onSubmit={(e) => {
				e.preventDefault();
				onSubmit(values);
			}}
		>
			<label className="form-control">
				<div className="label"><span className="label-text">Kategori</span></div>
				<select className="select select-bordered" value={values.kategori} onChange={(e) => setValues({ ...values, kategori: e.target.value as Category })}>
					{kategoriOptions.map((k) => (
						<option key={k.value} value={k.value}>{k.label}</option>
					))}
				</select>
			</label>

			<label className="form-control">
				<div className="label"><span className="label-text">Müdürlük</span></div>
				<input className="input input-bordered" value={values.mudurluk} onChange={(e) => setValues({ ...values, mudurluk: e.target.value })} />
			</label>

			<label className="form-control">
				<div className="label"><span className="label-text">Birim</span></div>
				<input className="input input-bordered" value={values.birim} onChange={(e) => setValues({ ...values, birim: e.target.value })} />
			</label>

			<label className="form-control">
				<div className="label"><span className="label-text">Kişi</span></div>
				<input className="input input-bordered" value={values.kisi} onChange={(e) => setValues({ ...values, kisi: e.target.value })} />
			</label>

			<label className="form-control">
				<div className="label"><span className="label-text">Ünvan</span></div>
				<input className="input input-bordered" value={values.unvan} onChange={(e) => setValues({ ...values, unvan: e.target.value })} />
			</label>

			<label className="form-control">
				<div className="label"><span className="label-text">Telefon</span></div>
				<input className="input input-bordered" value={values.telefon} onChange={(e) => setValues({ ...values, telefon: e.target.value })} />
			</label>

			<label className="form-control sm:col-span-2">
				<div className="label"><span className="label-text">Not</span></div>
				<textarea className="textarea textarea-bordered" rows={3} value={values.not} onChange={(e) => setValues({ ...values, not: e.target.value })} />
			</label>

			<div className="sm:col-span-2 flex justify-end gap-2 mt-2">
				<button type="button" className="btn" onClick={onCancel}>İptal</button>
				<button type="submit" className="btn btn-primary">Kaydet</button>
			</div>
		</form>
	);
}

export default function App() {
	useLoadOnMount();
	const { entries, addEntry, updateEntry, removeEntry } = useGuideStore();
	const [modalOpen, setModalOpen] = useState(false);
	const [editing, setEditing] = useState<GuideEntry | null>(null);
	const [query, setQuery] = useState("");
	const [filter, setFilter] = useState<"HEPSI" | Category>("HEPSI");

	const filtered = useMemo(() => {
		const q = query.trim().toLowerCase();
		return entries.filter((e) => {
			const matchesKategori = filter === "HEPSI" ? true : e.kategori === filter;
			const haystack = [e.kisi, e.birim, e.mudurluk, e.unvan, e.telefon, e.not].filter(Boolean).join(" ").toLowerCase();
			const matchesQuery = q.length === 0 || haystack.includes(q);
			return matchesKategori && matchesQuery;
		});
	}, [entries, query, filter]);

	return (
		<div className="min-h-screen">
			<div className="navbar bg-base-100 shadow-sm">
				<div className="container">
					<div className="flex items-center gap-3">
						<img src="/vite.svg" className="w-8 h-8" alt="logo" />
						<span className="text-xl font-semibold">Rehber Uygulaması</span>
					</div>
					<div className="ml-auto">
						<select className="select select-sm select-bordered" onChange={(e) => document.documentElement.setAttribute("data-theme", e.target.value)}>
							<option value="emerald">Emerald</option>
							<option value="corporate">Corporate</option>
							<option value="cupcake">Cupcake</option>
							<option value="dark">Dark</option>
							<option value="dracula">Dracula</option>
						</select>
					</div>
				</div>
			</div>

			<div className="container py-6 flex flex-col gap-4">
				<div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
					<div className="flex items-center gap-2">
						<h1 className="text-2xl font-bold">Rehber</h1>
						<span className="badge badge-success badge-lg">CRUD</span>
					</div>
					<div className="flex flex-1 gap-2">
						<label className="input input-bordered flex items-center gap-2 flex-1">
							<Search size={18} />
							<input
								type="text"
								className="grow"
								placeholder="Ara... (ad, birim, telefon)"
								value={query}
								onChange={(e) => setQuery(e.target.value)}
							/>
						</label>
						<select className="select select-bordered w-40" value={filter} onChange={(e) => setFilter(e.target.value as any)}>
							<option value="HEPSI">Tüm Kategoriler</option>
							{kategoriOptions.map((opt) => (
								<option key={opt.value} value={opt.value}>
									{opt.label}
								</option>
							))}
						</select>
						<button className="btn btn-primary" onClick={() => { setEditing(null); setModalOpen(true); }}>
							<Plus className="mr-2" size={18} /> Yeni Kayıt
						</button>
					</div>
				</div>

				{filtered.length === 0 ? (
					<div className="alert">
						<svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 shrink-0 stroke-info" fill="none" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
						<div>
							<h3 className="font-bold">Kayıt bulunamadı</h3>
							<div className="text-xs">Yeni bir kayıt ekleyin veya filtreleri değiştirin.</div>
						</div>
					</div>
				) : (
					<div className="grid grid-cols-1 md:grid-cols-2 gap-4">
						{filtered.map((e) => (
							<EntryCard
								key={e.id}
								entry={e}
								onEdit={() => { setEditing(e); setModalOpen(true); }}
								onDelete={() => removeEntry(e.id)}
							/>
						))}
					</div>
				)}
			</div>

			<input type="checkbox" className="modal-toggle" checked={modalOpen} onChange={() => setModalOpen(!modalOpen)} />
			<div className={`modal ${modalOpen ? "modal-open" : ""}`}>
				<div className="modal-box max-w-2xl">
					<h3 className="font-bold text-lg mb-4">{editing ? "Kaydı Düzenle" : "Yeni Kayıt"}</h3>
					<EntryForm
						initial={editing ?? undefined}
						onSubmit={(vals) => {
							if (editing) {
								updateEntry(editing.id, vals);
							} else {
								addEntry(vals);
							}
							setModalOpen(false);
							setEditing(null);
						}}
						onCancel={() => { setModalOpen(false); setEditing(null); }}
					/>
				</div>
				<label className="modal-backdrop" onClick={() => { setModalOpen(false); setEditing(null); }}>Kapat</label>
			</div>
		</div>
	);
}
