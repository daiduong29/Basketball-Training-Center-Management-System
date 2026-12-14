update zone_sport_center.classes
set level = case when program_type = 'Năng khiếu' then 'Năng khiếu' else 'Cơ bản' end
where program_type in ('Phong trào', 'Năng khiếu')
  and level is distinct from case when program_type = 'Năng khiếu' then 'Năng khiếu' else 'Cơ bản' end;
