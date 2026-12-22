"""TEMPORAL: falla a propósito para comprobar que un PR en rojo no se puede fusionar. Se borra."""


def test_falla_a_proposito():
    assert False, "fallo deliberado: si este PR se puede fusionar, el check obligatorio no sirve"
