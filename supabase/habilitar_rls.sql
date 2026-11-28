-- Ejecutar UNA VEZ en Supabase (SQL Editor) después de `python manage.py migrate`.
-- Activa Row Level Security en todas las tablas del esquema public.
-- Django se conecta con el rol "postgres" (que no se ve afectado), pero así
-- nadie puede leer los datos usando la API pública (anon key) de Supabase.
DO $$
DECLARE t record;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t.tablename);
  END LOOP;
END $$;

-- Módulos de inventario y citas
ALTER TABLE inventario_material ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventario_movimientoinventario ENABLE ROW LEVEL SECURITY;
ALTER TABLE citas_cita ENABLE ROW LEVEL SECURITY;
