import { BarChart, Bar, XAxis, YAxis, ResponsiveContainer, Tooltip } from 'recharts'

export default function TrendsChart({ trends }: { trends: any[] }) {
    return (
        <ResponsiveContainer width="100%" height={220}>
            <BarChart data={trends}>
                <XAxis dataKey="date" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="count" fill="#2563eb" radius={[5, 5, 0, 0]} />
            </BarChart>
        </ResponsiveContainer>
    )
}
