import java.awt.Graphics2D;
import java.awt.Polygon;
import java.awt.Color;
import java.awt.image.BufferedImage;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import javax.imageio.ImageIO;

/** Source artwork for the 32px items. Run with "java tools/dotium/DotiumSprites.java" from the repository root. */
class DotiumSprites {
    static final Path OUT = Path.of("src/main/resources/assets/dotopia/textures/item");
    static final int N = 32;
    static final int WHITE = 0xffffff, ICE = 0xb9f8ff, AQUA = 0x5fe6f5, DEEP = 0x429ab9;
    static final int LILAC = 0xede1ff, LIGHT = 0xd8dcf8, PEARL = 0xf6f7ff;
    static final int SHADE = 0x8184ac, MID = 0xb4bbda, DARK = 0x5a5a7d;
    final BufferedImage tile = new BufferedImage(N, N, BufferedImage.TYPE_INT_ARGB);
    final Graphics2D pen = tile.createGraphics();

    void face(int color, int... xy) {
        var polygon = new Polygon();
        for (int i = 0; i < xy.length; i += 2) polygon.addPoint(xy[i], xy[i + 1]);
        pen.setColor(new Color(color));
        pen.fillPolygon(polygon);
    }

    void ingot() {
        // Bevels, polished upper facets and a narrow cyan vein along the long edge.
        face(SHADE, 2,14, 22,3, 30,9, 30,16, 10,29, 2,23);
        face(MID, 2,14, 10,20, 10,28, 2,22);
        face(0x959ec6, 2,19, 5,22, 6,21, 10,25, 10,28, 2,22);
        face(LIGHT, 3,15, 9,20, 9,25, 6,22, 5,19, 3,19);
        face(ICE, 9,21, 11,20, 11,27, 10,28, 9,27);
        face(WHITE, 9,20, 11,20, 10,25, 9,23);
        face(0xa0aacd, 11,20, 30,9, 30,15, 11,27);
        face(0x878bb5, 11,22, 26,13, 24,18, 14,25, 11,25);
        face(0xc5c9e7, 12,26, 30,14, 30,16, 11,28);
        face(0x6eaaca, 11,25, 28,12, 28,15, 12,26);
        face(AQUA, 13,24, 20,19, 20,21, 13,25);
        face(ICE, 15,23, 18,21, 18,22, 15,24);
        face(AQUA, 23,17, 28,13, 28,15, 23,18);
        face(ICE, 25,16, 27,14, 27,15, 25,17);
        face(LIGHT, 2,14, 22,3, 30,9, 30,10, 10,22, 2,16);
        face(PEARL, 3,14, 22,4, 29,9, 10,21);
        face(0xd5ccf1, 3,14, 22,3, 24,5, 7,16);
        face(LILAC, 6,14, 23,4, 28,9, 10,20);
        face(0xd3dff6, 23,5, 29,9, 11,20, 14,16);
        face(0xeeeefe, 23,6, 25,8, 16,15, 11,18);
        face(ICE, 22,4, 24,4, 30,9, 27,10);
        face(AQUA, 25,6, 29,9, 27,9);
        face(ICE, 4,14, 10,10, 14,9, 6,15);
        face(WHITE, 5,15, 13,10, 10,13);
        face(PEARL, 8,16, 22,5, 20,9, 9,19);
        face(WHITE, 10,16, 21,7, 18,11, 12,16);
        face(WHITE, 9,20, 28,9, 26,11, 10,22);
        face(ICE, 2,14, 9,20, 9,22, 2,16);
        face(WHITE, 3,14, 6,15, 11,20, 9,21);
        face(WHITE, 26,9, 28,8, 29,9, 27,10);
    }

    void raw() {
        // Interlocking fragments around a taller, asymmetrically split crystal.
        face(DARK, 2,17, 10,13, 19,13, 27,14, 29,21, 25,26, 12,29, 3,24);
        face(MID, 2,17, 11,19, 9,26, 2,23);
        face(PEARL, 2,17, 8,17, 6,21, 2,20);
        face(SHADE, 2,20, 7,22, 9,26, 3,24);
        face(LIGHT, 21,22, 29,19, 26,25, 20,27);
        face(ICE, 21,23, 27,21, 24,24, 20,25);
        face(SHADE, 17,27, 26,23, 25,26, 18,28);
        face(0x636888, 22,14, 27,10, 30,14, 29,20, 23,21);
        face(MID, 22,14, 27,11, 30,14, 28,19, 24,20);
        face(PEARL, 22,14, 27,11, 30,14, 26,17);
        face(WHITE, 23,14, 26,12, 28,13, 25,15);
        face(LILAC, 27,16, 30,13, 30,15, 26,18);
        face(AQUA, 24,17, 26,16, 26,19, 24,20);
        face(DEEP, 9,9, 18,2, 21,2, 25,8, 24,14, 15,21, 9,17);
        face(MID, 9,10, 20,2, 25,8, 22,14, 15,19, 10,15);
        face(SHADE, 20,3, 25,8, 24,13, 21,15);
        face(0xc8cdf0, 20,3, 25,8, 22,10);
        face(ICE, 20,5, 22,9, 25,8, 22,12);
        face(0x92a2c6, 15,13, 21,7, 20,15, 15,19);
        face(LIGHT, 15,13, 20,8, 17,15, 15,17);
        face(AQUA, 15,18, 20,14, 21,10, 21,15, 15,20);
        face(ICE, 15,18, 18,16, 16,19, 15,20);
        face(ICE, 10,10, 15,14, 15,20, 10,16);
        face(AQUA, 11,13, 14,16, 15,20, 11,16);
        face(0xadb5dc, 10,10, 14,12, 15,18, 13,15, 12,15);
        face(LILAC, 9,9, 18,2, 21,2, 21,7, 15,14, 10,11);
        face(PEARL, 9,9, 18,2, 21,2, 18,7, 11,11);
        face(WHITE, 10,10, 17,5, 14,9, 11,11);
        face(LIGHT, 12,10, 18,6, 20,6, 16,10);
        face(WHITE, 12,11, 18,10, 21,6, 20,9, 15,14);
        face(ICE, 17,9, 20,5, 21,5, 21,8);
        face(WHITE, 16,4, 18,2, 21,2, 21,5, 19,4);
        face(0x666688, 3,14, 7,11, 13,15, 13,21, 9,23, 4,19);
        face(MID, 3,14, 7,12, 12,15, 12,20, 9,22, 4,18);
        face(LIGHT, 4,15, 9,17, 9,21, 5,18);
        face(ICE, 4,17, 9,20, 9,22, 4,19);
        face(AQUA, 4,18, 9,21, 12,19, 9,23);
        face(PEARL, 3,14, 6,12, 9,12, 12,15, 9,18, 5,15, 3,16);
        face(WHITE, 4,14, 6,12, 9,12, 7,14);
        face(0xd8e9fa, 7,13, 10,13, 12,15, 9,16);
        face(WHITE, 7,16, 12,15, 9,18);
        face(SHADE, 11,21, 20,15, 23,15, 25,18, 24,22, 17,28, 12,26);
        face(MID, 12,21, 20,16, 24,18, 24,21, 17,27, 12,25);
        face(LIGHT, 12,21, 18,23, 14,26, 12,25);
        face(0x949cbe, 17,23, 24,18, 23,21, 16,26);
        face(AQUA, 17,26, 23,20, 23,18, 24,21, 20,25);
        face(ICE, 19,24, 23,20, 22,22);
        face(LILAC, 11,21, 20,15, 22,15, 24,18, 17,23);
        face(WHITE, 12,21, 19,16, 17,19, 15,21);
        face(PEARL, 16,21, 20,16, 22,15, 21,19);
        face(WHITE, 15,22, 21,19, 24,17, 22,20, 17,23);
        face(ICE, 18,21, 22,19, 20,21);
        face(MID, 7,25, 11,23, 14,25, 13,29, 9,29);
        face(PEARL, 7,25, 11,23, 13,24, 10,27);
        face(WHITE, 8,25, 11,24, 10,26);
        face(AQUA, 9,28, 13,26, 12,28);
    }

    static int tint(int c, int target, double a) {
        int rgb = 0xff000000;
        for (int k : new int[]{0, 8, 16}) {
            int v = c >> k & 255, w = target >> k & 255;
            rgb |= (int)Math.round(v + (w - v) * a) << k;
        }
        return rgb;
    }

    void export(String name) throws IOException {
        pen.dispose();
        int frames = 24;
        var sheet = new BufferedImage(N, N * frames, BufferedImage.TYPE_INT_ARGB);
        for (int f = 0; f < frames; f++) {
            for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) {
                int c = tile.getRGB(x, y);
                if (c == 0) {
                    for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) {
                        if (x+dx >= 0 && x+dx < N && y+dy >= 0 && y+dy < N && tile.getRGB(x+dx,y+dy) != 0)
                            c = tint(0x504f70, 0x322e49, y / 32.0);
                    }
                } else {
                    double d = x + y * .40 - (f * 2.8 - 7);
                    double pulse = .5 + .5 * Math.sin(f * Math.PI / 12 + y * .18);
                    if ((c & 255) - (c >> 16 & 255) > 80) c = tint(c, ICE, pulse * .47);
                    c = tint(c, WHITE, .74 * Math.exp(-d*d / 3.5) + .17 * Math.exp(-d*d / 29));
                }
                sheet.setRGB(x, y + f*N, c);
            }
        }
        ImageIO.write(sheet, "png", OUT.resolve(name + ".png").toFile());
    }

    public static void main(String[] args) throws IOException {
        Files.createDirectories(OUT);
        var raw = new DotiumSprites();
        raw.raw();
        raw.export("raw_dotium");
        var ingot = new DotiumSprites();
        ingot.ingot();
        ingot.export("dotium_ingot");
        var star = new BufferedImage(16,16,BufferedImage.TYPE_INT_ARGB);
        for (int y=0; y<16; y++) for (int x=0; x<16; x++) {
            double a = Math.abs(x-7.5), b = Math.abs(y-7.5);
            if (a*b <= 3.8) star.setRGB(x,y, a+b < 5 ? 0xffffffff : 0xffaffbff);
        }
        ImageIO.write(star, "png", OUT.resolve("dotium_spark.png").toFile());
    }
}
