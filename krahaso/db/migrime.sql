-- Shtesa mbi baza që ekzistojnë. Çdo rresht zbatohet veçmas dhe lejohet të
-- dështojë: "duplicate column name" do të thotë thjesht se është bërë më parë.
ALTER TABLE produkti ADD COLUMN cmimi_min INTEGER;
ALTER TABLE produkti ADD COLUMN cmimi_max INTEGER;
ALTER TABLE produkti ADD COLUMN dyqane INTEGER DEFAULT 0;
