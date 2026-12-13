import java.awt.image.BufferedImage;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;

/** Run "java tools/dotium/DotiumTotem.java" from the repository root. Coordinates match TotemModel's pivots. */
class DotiumTotem {
    static final int SIZE = 32, FRAMES = 24;
    static final Path OUT = Path.of("src/main/resources/assets/dotopia/textures/item");
    static final String KEYS = "kpdvluicwWbgostfemh";
    static final int[] COLORS = {
        0x21152f, 0x392346, 0x624693, 0x9364ef, 0xc394ff, 0xe4cfff,
        0x809aef, 0x9feaff, 0xe5f9ff, 0xffffff,
        0x704737, 0x996344, 0xc28f60, 0xe3b481, 0xf6d5a0, 0xfff2d2,
        0x008466, 0x0bdea0, 0x8bffcf
    };

    static final String[] BODY = {
        "..uwwwwuuuuull..",
        ".Wulllllvvvvvvl.",
        ".lkppppppppppkv.",
        ".vkkkkkkkkkkkkd.",
        ".dkkftttttsokkd.",
        ".dkkfttsssookkd.",
        ".dkksoooooogkkd.",
        ".dkkgggstgggkkd.",
        ".dkkwhmttmhwkkd.",
        ".dkkhmmffmmhkkd.",
        ".dkkmeesteemkkd.",
        ".dkkssossoogkkd.",
        ".dkksoooooogkkd.",
        ".dkkoggggggbkkd.",
        ".dkkbbbbbbbbkkd.",
        "...kppppppppk...",
        "...kppddddppk...",
        "...kpdkvvkdpk...",
        "...kpvkkkkvpk...",
        "...kdkkkkkkdk...",
        "...kdkkkkkkdk...",
        "...kpvkkkkvpk...",
        "...kppkvvkppk...",
        "...dkkkddkkkd...",
        "...vkkppppkkv...",
        "...vkksttskkv...",
        "...vkksoookkv...",
        "...dkkogggkkd...",
        "....vkkbbkkv....",
        "....dkkkkkkd....",
        ".....vvvvvv....."
    };

    static final String[] WING = {
        "uwuuulllvd..",
        "vkkpppppkd..",
        "dkWWWWwwukd.",
        "dkwwuuuuWukd",
        ".dkccccwwWkd",
        ".dkwwwwccukd",
        "..dkccciwukd",
        "...dkiicclkd",
        "....dkwcilkd",
        "....dkwwclkd",
        "......dkiukd",
        "......dkkkkd",
        ".......dddd."
    };

    static final String[] GEM = {
        "...uw...",
        "..uWwu..",
        ".uWwwcl.",
        "uWwwccil",
        "lccwuuil",
        ".liculv.",
        "..vlul..",
        "...vl..."
    };

    static int shine(int rgb, double amount) {
        int color = 0xff000000;
        for (int shift = 0; shift <= 16; shift += 8) {
            int channel = (rgb >> shift) & 255;
            color |= (int)(channel + (255 - channel) * amount) << shift;
        }
        return color;
    }

    static void sheet(String suffix, String[] rows, int x0, int y0, boolean mirror) throws Exception {
        var sheet = new BufferedImage(SIZE, SIZE * FRAMES, BufferedImage.TYPE_INT_ARGB);
        for (int frame = 0; frame < FRAMES; frame++) {
            double phase = frame / (double)FRAMES;
            double pulse = Math.pow(.5 + .5 * Math.cos(phase * 4 * Math.PI), 3);
            for (int row = 0; row < rows.length; row++) {
                if (rows[row].length() != rows[0].length()) throw new IllegalStateException(rows[row]);
                for (int col = 0; col < rows[row].length(); col++) {
                    char pixel = rows[row].charAt(col);
                    if (pixel == '.') continue;
                    int x = mirror ? SIZE - 1 - x0 - col : x0 + col;
                    int y = y0 + row;
                    // A narrow glint sweeps along the crown, then out to both wingtips.
                    double distance = (rows == WING ? 12 - col + 12 : x) + y * .55;
                    double glint = Math.max(0, 1 - Math.abs(distance - (phase * 48 - 4)) / 3.5);
                    double light = switch (pixel) {
                        case 'e', 'm', 'h' -> .33 * pulse;
                        case 'k', 'p', 'b' -> 0;
                        case 'o', 'g', 's', 't', 'f' -> .14 * glint;
                        default -> .63 * glint + (rows == GEM ? .34 : .12) * pulse;
                    };
                    sheet.setRGB(x, frame * SIZE + y, shine(COLORS[KEYS.indexOf(pixel)], light));
                }
            }
        }
        var path = OUT.resolve("dotium_totem" + suffix + ".png");
        ImageIO.write(sheet, "PNG", path.toFile());
        Files.writeString(Path.of(path + ".mcmeta"), """
                {
                  "animation": { "frametime": 2, "interpolate": true }
                }
                """);
    }

    public static void main(String[] args) throws Exception {
        sheet("", BODY, 8, 1, false);
        sheet("_left", WING, 0, 13, false);
        sheet("_right", WING, 0, 13, true);
        sheet("_gem", GEM, 12, 17, false);
    }
}
