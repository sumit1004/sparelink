import { useState, lazy, Suspense } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { Lock, Check } from 'lucide-react'
import { useData, fields, Form, PageState, Table, act, Show, opts, display, Facts, Files, useMe, call, signedIn, Empty, csv, label, parseField, FieldList, upload, cache, toast } from '../ui'

const TrendsChart = lazy(() => import('../components/TrendsChart'))

function metricTone(k: string, v: any) {
    const n = Number(v)
    if (!Number.isFinite(n) || n <= 0) return ''
    if (['critical', 'pending_reservations'].includes(k)) return 'urgent'
    if (['eligible_offers', 'fulfilled_value', 'accepted_reservations'].includes(k)) return 'ok'
    return 'active'
}

export function Metrics({ items }: any) {
    return (
        <div className="metrics">
            {Object.entries(items).map(([k, v]) => (
                <article className={`metric-card ${metricTone(k, v)}`} key={k}>
                    <small>{label(k)}</small>
                    <strong>{display(v)}</strong>
                </article>
            ))}
        </div>
    )
}

function ProportionBars({ data }: { data: Record<string, any> }) {
    const entries = Object.entries(data || {})
    if (!entries.length) return null
    const max = Math.max(1, ...entries.map(([, v]) => Number(v) || 0))
    return (
        <div className="bar-rows">
            {entries.map(([k, v]) => (
                <div className="bar-row" key={k}>
                    <span>{label(k)}</span>
                    <div className="bar-track" aria-hidden="true">
                        <div className="bar-fill" style={{ width: `${Math.round(((Number(v) || 0) / max) * 100)}%` }} />
                    </div>
                    <strong className="num" style={{ textAlign: 'right' }}>{display(v)}</strong>
                </div>
            ))}
        </div>
    )
}

export function Dashboard({ side, reports }: any) {
    const me = useMe(), [filters, set] = useState('')
    const supplier = side === 'supplier'
    const q = useData('/reports?side=' + (supplier ? 'supplier' : 'buyer') + '&overview=' + !reports + '&' + filters)
    const locations = useData('/locations'), cats = useData('/categories'), notes = useData('/notifications')
    const d = q.data
    const unreadCount = notes.data?.filter((x: any) => !x.read).length || 0
    return <>
        <div className="panel" style={{ paddingBlock: 12 }}>
            <div className="bar">
                <div className="actions">
                    {!supplier && me.permissions.some((x: string) => ['maintain', 'buy'].includes(x)) && <Link className="btn" to="/app/factory/breakdowns/new">+ Report breakdown</Link>}
                    {supplier && <Link className="btn" to="/app/supplier/requests">Review incoming requests</Link>}
                    <Link className="secondary num" style={{ display: 'inline-flex', alignItems: 'center', gap: 5, minHeight: 36, padding: '0 12px', borderRadius: 6 }} to="/app/notifications">{unreadCount} unread notifications</Link>
                </div>
                {reports && d && <button type="button" onClick={() => csv([{ ...d.metrics, ...d.performance, ...d.pools }])}>Export performance</button>}
            </div>
        </div>
        {reports && <div className="panel"><Form schema={fields('start?:date end?:date location? category?', { location: opts(locations.data), category: opts(cats.data) })} onDone={(b: any) => set(new URLSearchParams(b).toString())} submit="Apply filters" /></div>}
        <PageState q={q} />
        {d && <>
            <Metrics items={d.metrics} />
            <div className="split">
                <section className="panel">
                    <div className="panel-head"><h2>{supplier ? 'Enquiries' : 'Breakdowns'} by month</h2><span className="meta">Monthly volume</span></div>
                    {d.trends.length ? <Suspense fallback={<div className="skeleton">Loading chart…</div>}><TrendsChart trends={d.trends} /></Suspense> : <Empty text="No recorded activity for this period." />}
                </section>
                <section className="panel">
                    <div className="panel-head"><h2>Rescue Ladder</h2><span className="meta">Pool distribution</span></div>
                    {Object.keys(d.pools).length ? <ProportionBars data={d.pools} /> : <Empty text="No sourcing targets yet." />}
                    <h3>Urgency</h3>
                    {Object.keys(d.urgency).length ? <ProportionBars data={d.urgency} /> : <p className="meta">No active urgency breakdown</p>}
                </section>
            </div>
            <section className="panel">
                <div className="panel-head"><h2>Performance</h2><span className="meta">Times in minutes · rates in percent</span></div>
                <Facts row={d.performance} />
            </section>
            <section className="panel">
                <div className="panel-head"><h2>Upcoming deadlines</h2><span className="num meta">{d.deadlines.length} open</span></div>
                <Table rows={d.deadlines} cols={supplier ? 'request deadline' : 'id title deadline'} />
            </section>
            {reports && <div className="panel"><h2>Supply performance</h2><Table rows={d.vendors} exportable cols="name requests responses fulfilled" />{!supplier && <><h2>Unsuccessful sourcing</h2><Table rows={d.failures} cols="request reason" exportable /></>}</div>}
            <section className="panel"><h2>Recent activity</h2><Timeline rows={d.activity} /></section>
        </>}
    </>
}

export function Timeline({ rows = [] }: any) {
    const me = useMe()
    return <div className="timeline">{!rows.length && <Empty />}{rows.map((x: any) => <article key={x.id}><small>{display(x.created, me.user.preferences.timezone)} · {x.actor ? 'User #' + x.actor : 'System'}</small><strong>{x.action}</strong>{x.info && <span>{display(x.info)}</span>}</article>)}</div>
}

function Addresses() {
    const q = useData('/locations'), me = useMe()
    const [points, set] = useState<any[]>([])
    function form(item: any, close: any) {
        return <>{me.geocoding ? <Form schema={fields('address')} onDone={async (b: any) => set(await call('/locations/geocode?address=' + encodeURIComponent(b.address)))} submit="Find coordinates" /> : <p>Geocoding unavailable. Enter confirmed coordinates manually.</p>}
            {points.map((p, i) => <p key={i}>{p.name} · {p.lat}, {p.lon}</p>)}
            <Form schema={fields('name address lat?:number lon?:number visible?:check', {}, { visible: 'Share this address and coordinates with authorized network participants' })} initial={item} path={'/locations?id=' + (item.id || 0)} onDone={close} /></>
    }
    return <><PageState q={q} /><Table rows={q.data} cols="id name address lat lon visible" actions={(r: any) => <><Show title="Edit">{(close: any) => form(r, close)}</Show><button type="button" onClick={() => act('/locations/' + r.id + '/archive', {}, 'Archive this location?')}>Archive</button></>} />
        <Show title="Add location">{(close: any) => form({}, close)}</Show></>
}

function OnboardingWizard({ b, categories, locations }: any) {
    const steps = [
        { title: 'Identity', schema: fields('name country city') },
        { title: 'Contact', schema: fields('contact:email phone', {}, { contact: 'Business contact email', phone: 'Business phone number' }) },
        { title: 'Locations', schema: [] },
        { title: 'Participation', schema: fields('kind:factory|supplier|dealer|both description?:area hours? delivery? certifications?') },
        { title: 'Industry', schema: fields('industry categories?:multi', { categories: opts(categories) }) },
        { title: 'Documents', schema: fields('files?:file') },
        { title: 'Preferences', schema: fields('timezone discoverable?:check receiving?:check peers?:check pools:multi urgency?:json review_all?:check', { pools: b.platform.order }, { timezone: 'IANA time zone (e.g. UTC, Asia/Kolkata)', urgency: 'Urgency delays in minutes · JSON map, {} inherits platform defaults', review_all: 'Require technical approval for every match' }) },
        { title: 'Verification', schema: fields('submit?:check', {}, { submit: 'Submit business for administrator verification' }) }
    ]
    const allFields = steps.flatMap(s => s.schema)
    const hasComplete = Boolean(b.name && b.country && b.city && b.profile?.contact && b.profile?.phone && b.profile?.industry && locations.length > 0)
    const initialCompleted = Math.max(Number(b.profile?.onboarding_completed || 0), b.state !== 'draft' || hasComplete ? 8 : 0)
    const [completed, setCompleted] = useState(initialCompleted)
    const [step, setStep] = useState(() => {
        if (b.state === 'verified') return 0
        if (b.state === 'submitted') return 7
        return Math.min(7, Math.max(0, Number(b.profile?.onboarding_step ?? initialCompleted)))
    })
    const [error, setError] = useState('')
    const [notice, setNotice] = useState('')
    const maxUnlocked = b.state !== 'draft' || hasComplete ? 7 : Math.min(7, Math.max(completed, step))
    const defaults: Record<string, any> = {}
    const rawDefaults: Record<string, any> = { timezone: 'UTC', receiving: true, pools: b.platform.order, urgency: {}, ...b, ...b.profile, ...b.policies, submit: b.state !== 'verified' }
    for (const f of allFields) {
        if (f.type === 'file') { defaults[f.key] = undefined; continue }
        let v = rawDefaults[f.key]
        if (f.type === 'json' && v !== undefined) v = JSON.stringify(v, null, 2)
        defaults[f.key] = f.type === 'multi' ? (v || []).map(String) : v ?? (f.type === 'check' ? false : '')
    }
    const { register, control, watch, handleSubmit, resetField, formState: { isSubmitting } } = useForm({ defaultValues: defaults })
    async function persistStep(values: any, advance: boolean) {
        setError(''); setNotice('')
        try {
            steps[step].schema.forEach((f: any) => parseField(f, values[f.key]))
            if (step === 2 && !locations.length) throw Error('Add at least one business location before continuing.')
            const willSubmit = step === 7 ? Boolean(values.submit) : false
            if (willSubmit) {
                if (!locations.length) throw Error('Add at least one business location in Step 3 (Locations) before submitting for verification.')
                const missing = [!values.contact && 'Business contact email (Step 2)', !values.phone && 'Business phone number (Step 2)', !values.industry && 'Industry (Step 5)'].filter(Boolean)
                if (missing.length) throw Error('Complete ' + missing.join(', ') + ' before submitting.')
            }
            const body: Record<string, any> = {}
            const currentKeys = new Set(steps[step].schema.map((f: any) => f.key))
            for (const f of allFields) {
                if (f.type === 'file') continue
                const raw = values[f.key]
                if (step < 7 && !currentKeys.has(f.key)) {
                    if ((raw === '' || raw == null) && !f.optional) continue
                    if (f.type === 'multi' && (!Array.isArray(raw) || !raw.length) && !f.optional) continue
                }
                const parsed = parseField(f, raw)
                if (parsed !== undefined) body[f.key] = parsed
            }
            const selected = Array.from((values.files as FileList) || []).filter((x: any): x is File => x instanceof File)
            if (selected.length) {
                const ids: number[] = []
                for (const file of selected) ids.push(await upload(file))
                await call('/businesses/documents', { files: ids })
                resetField('files')
            }
            const nextCompleted = Math.max(completed, advance ? step + 1 : step)
            const nextStep = advance && step < 7 ? step + 1 : step
            const result = await call('/businesses/current', { ...body, submit: willSubmit, onboarding_step: nextStep, onboarding_completed: nextCompleted })
            toast(result?.message || 'Saved')
            await cache.invalidateQueries()
            setCompleted(nextCompleted)
            if (step < 7 && advance) {
                setStep(nextStep)
                setNotice('Saved ' + steps[step].title + '. Continue with ' + steps[nextStep].title + '.')
            } else if (step < 7) {
                setNotice('Saved ' + steps[step].title + '.')
            } else {
                setNotice(willSubmit ? 'Business submitted for administrator verification. Workspace access remains limited until verified.' : 'Onboarding progress saved without submitting.')
                if (b.state === 'verified' && result?.state === 'draft') location.assign('/app')
            }
        } catch (e: any) { setError(e.message) }
    }
    const saveStep = handleSubmit(values => persistStep(values, true))
    const saveCurrentOnly = handleSubmit(values => persistStep(values, false))
    const currentValues = watch()
    const pct = Math.min(100, Math.round((Math.max(completed, step) / 8) * 100))
    return <>
        <div className="bar"><small className="meta num">{Math.min(8, completed)} of 8 onboarding steps saved</small><small className="mono">{pct}%</small></div>
        <div className="progress-bar" aria-hidden="true"><div className="progress-fill" style={{ width: pct + '%' }} /></div>
        <div className="stepsBar" role="tablist" aria-label="Onboarding steps">{steps.map((x, i) => {
            const locked = i > maxUnlocked
            return <button type="button" key={x.title} role="tab" aria-selected={i === step} aria-current={i === step ? 'step' : undefined} data-locked={locked ? 'true' : undefined} title={locked ? 'Complete and save Step ' + (maxUnlocked + 1) + ' (' + steps[maxUnlocked].title + ') first' : undefined} className={i === step ? 'active' : locked ? 'locked' : 'done'} onClick={() => {
                if (i === step) return
                if (locked) { setNotice(''); setError('Complete and save Step ' + (maxUnlocked + 1) + ' (' + steps[maxUnlocked].title + ') before opening Step ' + (i + 1) + ' (' + x.title + ').'); return }
                setError(''); setNotice(''); setStep(i)
            }}>{i + 1}. {x.title} {locked ? <Lock size={12} aria-hidden="true" /> : i < completed && i !== step ? <Check size={12} aria-hidden="true" /> : null}</button>
        })}</div>
        {b.state === 'submitted' && <p>Verification status: <strong>Submitted</strong> · Awaiting administrator review. You may still review or update details and resubmit below.</p>}
        {(b.state === 'rejected' || b.state === 'documents requested') && <p role="alert">Administrator review status: {b.state}. Check notifications for feedback, update your details, and resubmit.</p>}
        <div hidden={step !== 2}><h3>Business locations ({locations.length})</h3><p>Add at least one site before continuing to Participation or submitting for verification.</p><Addresses /></div>
        <form onSubmit={saveStep} noValidate>
            {steps.map((section, i) => <div key={section.title} hidden={i !== step}>
                {i !== 2 && <FieldList schema={section.schema} register={register} control={control} />}
                {i === 5 && <><h3>Uploaded documents ({b.files?.length || 0})</h3>{b.files?.length ? <Files files={b.files} /> : <p>No business documents uploaded yet.</p>}</>}
                {i === 7 && <><p>Changing identity or participation requires verification again. Leave unchecked to save without submitting.</p><Facts row={{ name: currentValues.name, country: currentValues.country, city: currentValues.city, contact: currentValues.contact, phone: currentValues.phone, locations: locations.length, kind: currentValues.kind, industry: currentValues.industry, categories: (currentValues.categories || []).length, documents: b.files?.length || 0, timezone: currentValues.timezone, pools: currentValues.pools }} /></>}
            </div>)}
            {notice && <p role="status">{notice}</p>}
            {error && <p role="alert">{error}</p>}
            <div className="actions">{step > 0 && <button disabled={isSubmitting} type="button" onClick={() => { setError(''); setNotice(''); setStep(step - 1) }}>Back</button>}{step < 7 && <button disabled={isSubmitting} type="button" onClick={saveCurrentOnly}>Save</button>}<button className="btn" disabled={isSubmitting}>{isSubmitting ? 'Saving…' : step < 7 ? 'Save & Continue' : b.state === 'submitted' ? 'Save & Resubmit' : Boolean(currentValues.submit) ? 'Submit for verification' : 'Save progress'}</button></div>
        </form></>
}

export function OnboardingPage() {
    const me = useMe(), q = useData('/businesses/current'), cats = useData('/categories'), locs = useData('/locations')
    if (q.isPending || cats.isPending || locs.isPending) return <PageState q={{ isLoading: true }} />
    if (q.error || cats.error || locs.error) return <PageState q={q.error ? q : cats.error ? cats : locs} />
    const b = q.data
    return <div className="panel">
        <div className="panel-head">
            <div><h2>{b.name}</h2><small>Business verification workflow</small></div>
            <div className="actions"><span className={'badge ' + b.state}>{b.state}</span><Link to="/app/notifications">View verification updates</Link>{b.state === 'verified' && <Link to="/app/settings">Manage workspace settings</Link>}</div>
        </div>
        {b.state === 'verified' && <p>Your business is verified. You can review your onboarding profile below or manage account and security preferences in <Link to="/app/settings">Settings</Link>.</p>}
        {me.permissions.includes('manage') ? <OnboardingWizard key={b.id} b={b} categories={cats.data} locations={locs.data} /> : <p>Only a business administrator with management permission can complete or edit business onboarding.</p>}</div>
}

export function SettingsPage() {
    const me = useMe(), q = useData('/businesses/current'), cats = useData('/categories'), locs = useData('/locations')
    if (q.isPending || cats.isPending || locs.isPending) return <PageState q={{ isLoading: true }} />
    if (q.error || cats.error || locs.error) return <PageState q={q.error ? q : cats.error ? cats : locs} />
    const b = q.data
    const currentMembership = me.memberships.find((m: any) => m.id === me.workspace)
    return <>
        <div className="split">
            <div className="panel">
                <div className="panel-head"><h2>Account profile</h2><span className="meta">Signed-in identity</span></div>
                <Facts row={{ name: me.user.name, email: me.user.email, phone: me.user.phone, roles: currentMembership?.roles || [] }} />
            </div>
            <div className="panel">
                <div className="panel-head"><h2>Notifications &amp; security</h2><span className="meta">Email {me.mail ? 'configured' : 'unavailable'} · Push {me.push ? 'configured' : 'unavailable'}</span></div>
                <Form idPrefix="pref-" schema={fields('timezone email?:check push?:check')} initial={{ timezone: b.profile?.timezone || 'UTC', ...me.user.preferences }} path="/users/preferences" />
                <div className="actions"><Link to="/forgot">Reset password</Link><button type="button" onClick={async () => { if (await act('/users/revoke', {}, 'Sign out on all devices?')) { signedIn(null); location.assign('/login') } }}>Revoke all sessions</button></div>
            </div>
        </div>
        <div className="panel">
            <div className="panel-head"><h2>Organization profile</h2><span className={'badge ' + b.state}>{b.state}</span></div>
            {b.state === 'verified' ? (me.permissions.includes('manage') ? <OnboardingWizard key={b.id} b={b} categories={cats.data} locations={locs.data} /> : <Facts row={{ name: b.name, kind: b.kind, country: b.country, city: b.city, contact: b.profile?.contact, phone: b.profile?.phone, industry: b.profile?.industry, locations: locs.data.length }} />) : <>
                <p>Complete and submit the onboarding wizard to unlock full organization settings.</p>
                <Facts row={{ name: b.name, kind: b.kind, state: b.state, contact: b.profile?.contact, phone: b.profile?.phone, locations: locs.data.length, industry: b.profile?.industry, onboarding_steps_completed: (b.profile?.onboarding_completed || 0) + ' of 8' }} />
                <div className="actions"><Link className="btn" to="/app/onboarding">Open Business Onboarding Wizard</Link><Link to="/app/notifications">View verification updates</Link></div></>}
        </div>
    </>
}

export function Team() {
    const q = useData('/memberships'), d = q.data
    if (!d) return <PageState q={q} />
    const roles = { roles: d.roles }
    return <>
        <div className="panel"><div className="panel-head"><h2>Workspace members</h2><Show title="Invite member">{(close: any) => <Form path="/invitations" schema={fields('email:email roles:multi', roles)} onDone={close} />}</Show></div>
            <Table rows={d.members} cols="name email roles state" actions={(r: any) => <Show title="Manage">{(close: any) => <Form schema={fields('roles:multi state:active|suspended|removed', roles)} initial={r} path={'/memberships/' + r.id} onDone={close} />}</Show>} /></div>
        <div className="panel"><h2>Pending invitations</h2><Table rows={d.invitations} cols="email roles expires" actions={(r: any) => ['resend', 'revoke'].map(x => <button type="button" key={x} onClick={() => act('/invitations/' + r.id + '/' + x)}>{x}</button>)} /></div>
        <div className="panel"><h2>Membership activity</h2><Timeline rows={d.activity} /></div>
    </>
}

export function Notifications() {
    const q = useData('/notifications'), me = useMe()
    function link(r: any) {
        if (r.entity === 'messages') return '/app/messages?target=' + r.info.target
        if (r.entity === 'businesses') return me.memberships.find((x: any) => x.id === me.workspace)?.state === 'verified' ? '/app/settings' : '/app/onboarding'
        if (r.entity === 'business_relationships') return me.permissions.includes('sell') ? '/app/supplier/network' : '/app/factory/network'
        if (r.entity === 'reservations') return '/app/' + (r.side === 'supplier' ? 'supplier' : 'factory') + '/reservations'
        if (r.entity === 'sourcing_targets' && (r.side === 'supplier' || r.action === 'Physical confirmation requested') && r.action !== 'Request superseded' && r.action !== 'Request cancelled') return '/app/supplier/requests/' + r.ref
        if (r.side === 'supplier' && r.request) return r.entity === 'supplier_responses' ? '/app/supplier/offers' : '/app/supplier/requests'
        if (r.request) return '/app/factory/breakdowns/' + r.request
        return r.entity === 'support_cases' ? '/app/support' : '/app/team'
    }
    return <div className="panel"><div className="panel-head"><h2>Notification feed</h2><button type="button" onClick={() => act('/notifications/0/read')}>Mark all read</button></div><PageState q={q} />
        <Table rows={q.data} cols="action info created read" actions={(r: any) => <><Link to={link(r)} onClick={() => act('/notifications/' + r.id + '/read')}>Open</Link>{!r.read && <button type="button" onClick={() => act('/notifications/' + r.id + '/read')}>Mark read</button>}</>} /></div>
}

export function Messages({ request, target }: any) {
    const me = useMe(), [params] = useSearchParams()
    const b = me.memberships.find((x: any) => x.id === me.workspace)
    const verified = b?.state === 'verified'
    const [id, set] = useState(target || Number(params.get('target')))
    const q = useData('/conversations', verified), m = useData('/messages/' + id, verified && id > 0)
    if (!verified) {
        return <div className="panel"><h2>Sourcing &amp; Business Messages</h2>
            <Empty text="Messaging unlocks after administrator verification." />
            <p>Once your business ({b?.name}) is verified, conversations with approved suppliers, local dealers, peers, and buyers will appear here per sourcing request.</p>
            <Link className="btn" to="/app/onboarding">Continue business onboarding</Link></div>
    }
    const list = q.data?.filter((x: any) => !request || x.request === request) || []
    const active = list.find((x: any) => x.id === id)
    const threadView = id > 0 ? (
        <div className="msg-thread">
            <div className="panel-head">
                <div><h3>{active ? `${active.name} · Request #${active.request}` : 'Conversation #' + id}</h3>{active?.title && <small>{active.title} · {active.pool}</small>}</div>
                <button type="button" onClick={() => act('/messages/' + id + '/read')}>Mark read</button>
            </div>
            <PageState q={m} />
            {m.data && <>
                {!m.data.length && <Empty text="No messages in this conversation yet. Send the first message below." />}
                <div className="msg-list">{m.data.map((x: any) => (
                    <article key={x.id} className={`msg-bubble ${x.actor === me.user.id ? 'mine' : ''}`}>
                        <div className="bar"><strong style={{ fontSize: '.88rem' }}>{x.sender}</strong><small>{display(x.created, me.user.preferences.timezone)}</small></div>
                        <p style={{ margin: '6px 0' }}>{x.body}</p>
                        <Files files={x.files} />
                    </article>
                ))}</div>
                <Form key={id + '-' + m.data.length} path={'/messages/' + id} schema={fields('body:area files?:file')} submit="Send message" />
            </>}
        </div>
    ) : <Empty text="Select a conversation from the list to view history or send a message." />

    if (target) return <div className="panel">{threadView}</div>
    return (
        <div className="msg-layout">
            <section className="panel">
                <div className="panel-head"><h2>Conversations</h2><span className="num meta">{list.length} active</span></div>
                <PageState q={q} />
                {q.data && !list.length ? <Empty text="No sourcing conversations yet." /> : <Table rows={list} cols="request title name pool request_state unread" actions={(r: any) => <button type="button" className={r.id === id ? 'btn' : ''} onClick={() => set(r.id)}>{r.id === id ? 'Open' : 'View'}</button>} />}
            </section>
            <section className="panel">{threadView}</section>
        </div>
    )
}

export function Support() {
    const q = useData('/support')
    return <>
        <div className="panel"><div className="panel-head"><h2>Open support case</h2><span className="meta">Platform assistance</span></div><Form path="/support" schema={fields('category request?:number message:area')} submit="Open case" /></div>
        <div className="panel"><div className="panel-head"><h2>Submitted cases</h2></div><PageState q={q} /><Table rows={q.data} cols="id category request message state resolution" /></div>
    </>
}
