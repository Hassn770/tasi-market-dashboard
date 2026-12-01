import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto max-w-md py-24 text-center">
      <p className="tabular text-5xl font-bold text-accent">404</p>
      <h1 className="mt-4 text-lg font-semibold">Page not found</h1>
      <p lang="ar" className="text-stone-700">
        الصفحة غير موجودة
      </p>
      <Link
        href="/"
        className="mt-6 inline-block rounded-md bg-accent/15 px-4 py-2 text-sm text-accent hover:bg-accent/25"
      >
        Back to dashboard
      </Link>
    </div>
  );
}
