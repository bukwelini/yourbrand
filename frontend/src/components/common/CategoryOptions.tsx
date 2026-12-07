import type { Category } from "../../types/business";

export default function CategoryOptions({
  categories,
}: {
  categories: Category[];
}) {
  const parents = categories
    .filter((category) => category.parent_id === null)
    .sort((a, b) => a.name.localeCompare(b.name));

  return (
    <>
      {parents.flatMap((parent) => {
        const children = categories
          .filter((category) => category.parent_id === parent.id)
          .sort((a, b) => a.name.localeCompare(b.name));
        return [
          <option key={parent.id} value={parent.id}>
            {parent.name}
          </option>,
          ...children.map((child) => (
            <option key={child.id} value={child.id}>
              - {child.name}
            </option>
          )),
        ];
      })}
    </>
  );
}
