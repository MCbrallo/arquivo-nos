import Atlas from "@/components/Atlas";
import "./atlas.css";
/* O armazón vai despois porque é o que manda sobre a colocación: as catro
   zonas, o detalle único e o pé. `atlas.css` segue a levar o interior das
   fichas, que non cambia de sitio por cambiar de armazón. */
/* E a pantalla insignia, que é a que manda na composición desde hoxe.
   `armazon.css` queda porque aínda serve o interior do dossier e as
   superficies grandes; o que muda é onde vai cada rexión. */
import "./insignia.css";

/**
 * A porta principal do ARQUIVO NÓS: o atlas.
 *
 * A interface escura anterior consérvase en /classico mentres se remata de
 * levar todo o seu contido aquí. Non se borra nada que aínda sirva.
 */
export default function Paxina() {
  return <Atlas />;
}
