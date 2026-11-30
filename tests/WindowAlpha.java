// SPDX-License-Identifier: MIT
// Run with the IDE's JBR on a dedicated, composited X11 display.
import java.awt.*;
import java.awt.image.BufferedImage;
import javax.imageio.ImageIO;
import javax.swing.*;

public class WindowAlpha {
    static final Color[] backgrounds = {new Color(32,64,160), new Color(224,192,64)};
    static final int x = 240, y = 220;
    static JWindow base, overlay;
    static Color background = backgrounds[0];
    static final BufferedImage icon = new BufferedImage(96,32,BufferedImage.TYPE_INT_ARGB_PRE);

    static JComponent painted(boolean floating) {
        return new JComponent() {
            protected void paintComponent(Graphics gr) {
                Graphics2D g = (Graphics2D) gr.create();
                g.setComposite(AlphaComposite.Src);
                g.setColor(floating ? new Color(0,true) : background);
                g.fillRect(0,0,getWidth(),getHeight());
                g.setComposite(AlphaComposite.SrcOver);
                g.drawImage(icon, floating ? 0 : 12, floating ? 0 : 80, null);
                g.dispose();
            }
        };
    }

    static void setup() {
        for (int row=0;row<32;row++)
            for (int col=0;col<96;col++)
                icon.setRGB(col,row,col<32 ? 0 : col<64 ? 0x80ff0000 : 0xff00ff00);
        base = new JWindow();
        base.setFocusableWindowState(false);
        base.setContentPane(painted(false));
        base.setBounds(x,y,360,180);
        base.setVisible(true);
        overlay = new JWindow(base);
        overlay.setFocusableWindowState(false);
        overlay.setBackground(new Color(0,true));
        overlay.setContentPane(painted(true));
        overlay.setBounds(x+20,y+20,96,32);
        overlay.setVisible(true);
    }

    static Color expected(int band) {
        if (band == 0) return background;
        if (band == 2) return Color.GREEN;
        return new Color(128+(background.getRed()*127+127)/255,
                (background.getGreen()*127+127)/255,(background.getBlue()*127+127)/255);
    }

    static void verify(BufferedImage image, int col, int row, Color wanted) {
        Color got = new Color(image.getRGB(col,row));
        if (Math.abs(got.getRed()-wanted.getRed())>1 || Math.abs(got.getGreen()-wanted.getGreen())>1 ||
            Math.abs(got.getBlue()-wanted.getBlue())>1)
            throw new AssertionError(String.format("xy=%d,%d expected=%06x actual=%06x",
                    x+col,y+row,wanted.getRGB()&0xffffff,got.getRGB()&0xffffff));
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 0) throw new IllegalArgumentException("pass a command that writes the composited display as a PNG");
        Robot robot = new Robot();
        SwingUtilities.invokeAndWait(WindowAlpha::setup);
        try {
            for (int frame=0;frame<8;frame++) {
                final int phase=frame%2, pos=phase==0?20:170;
                SwingUtilities.invokeAndWait(() -> {
                    background=backgrounds[phase];
                    base.repaint();
                    overlay.setLocation(x+pos,y+20);
                    overlay.repaint();
                });
                robot.waitForIdle();
                robot.delay(240);
                Process capture = new ProcessBuilder(args).redirectError(ProcessBuilder.Redirect.INHERIT).start();
                BufferedImage screen = ImageIO.read(capture.getInputStream());
                if (capture.waitFor()!=0 || screen==null) throw new IllegalStateException("display capture failed");
                BufferedImage image = screen.getSubimage(x,y,360,180);
                for (int band=0;band<3;band++) {
                    verify(image,pos+16+32*band,36,expected(band));
                    verify(image,12+16+32*band,96,expected(band));
                }
                verify(image,(phase==0?170:20)+48,36,background);
                System.out.printf("frame=%d background=%06x overlayX=%d ok%n",frame,background.getRGB()&0xffffff,pos);
            }
        } finally {
            SwingUtilities.invokeAndWait(() -> { overlay.dispose(); base.dispose(); });
        }
    }
}
