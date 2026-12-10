/**
 * A voz da casa: Galicia Futura, tres capas superpostas.
 *
 * Costa deseñou tres tipos modulares para a Cidade da Cultura, e cada un
 * leva un terzo do debuxo de cada letra. Por separado non se le ningún; os
 * tres na mesma posición si. Permiso expreso da Cidade da Cultura, agosto
 * de 2026.
 *
 * ## Por que isto é un compoñente e non tres etiquetas escritas a man
 *
 * Escribir tres veces o mesmo texto no JSX ten dous problemas que non se
 * ven ata que pasan:
 *
 * **Un lector de pantalla lería a palabra tres veces.** Aquí só a primeira
 * capa é texto; as outras dúas van `aria-hidden`.
 *
 * **E á terceira vez que alguén edite o texto, cambiará dúas das tres.**
 * Entón unha capa dirá unha cousa e as outras outra, e o resultado non é un
 * erro visible: é un borrón que parece un problema de fontes.
 *
 * ## A tipografía non ten maiúsculas
 *
 * Só ten `a` a `z`, cifras, algúns signos e os acentos galegos, que é
 * xustamente o que fai posible usala nun sitio en galego. **Non ten `A` a
 * `Z`.** Por iso o texto se pasa a minúscula aquí dentro, sen preguntar:
 * un cadrado baleiro na pantalla sería un erro noso.
 *
 * O que non se pode arranxar aquí é un signo que non exista, como `(` ou
 * `«`, porque cambialo mudaría o que di a frase. Diso encárgase a porta
 * `scripts/glifos.py`, que le o cmap real dos tres ficheiros e comproba
 * cada texto que pasa por aquí.
 */
export function Casa({ children, className = "", as: Como = "span" }: {
  children: string;
  className?: string;
  as?: "span" | "b" | "h1" | "h2" | "h3" | "p";
}) {
  const t = children.toLowerCase();
  return (
    <Como className={`verba-casa ${className}`.trim()}>
      <i className="c1">{t}</i>
      <i className="c2" aria-hidden="true">{t}</i>
      <i className="c3" aria-hidden="true">{t}</i>
    </Como>
  );
}
